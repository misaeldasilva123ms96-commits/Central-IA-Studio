import os
import asyncio
import json
import socket
import subprocess
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from .adaptive import ActivityLock
from .domain import build_command, thinking_value, bundled_engine

class Engine:
    def __init__(self, store):
        self.store = store
        self.process = None
        self.active_path = None
        self.launch_profile = None
        self.started = None
        self.stopped = False
        self.log_handle = None
        self.request_key = None
        self.cancelled = False
        self.kind = "koboldcpp"
        self.abort_event = asyncio.Event()
        self.idle_minutes = 0
        self.ready_process = None
        self.last_activity = time.monotonic()
        self.generation_lock = ActivityLock(self)
        self.lifecycle_lock = asyncio.Lock()
        self._http_pool=None
        self._http_clients={}

    @property
    def url(self):
        return self.store.get('settings',{}).get('engine_url','http://127.0.0.1:5001')

    def _new_client(self):
        return httpx.AsyncClient(base_url=self.url,timeout=httpx.Timeout(15,read=180),trust_env=False,follow_redirects=False)

    async def open_http_pool(self):
        self._http_pool=True

    async def close_http_pool(self):
        clients=list(self._http_clients.values());self._http_clients.clear();self._http_pool=None
        for client in clients:await client.aclose()

    @asynccontextmanager
    async def client(self):
        if not self._http_pool:
            async with self._new_client() as client:yield client
        else:
            url=self.url
            if url not in self._http_clients:
                if len(self._http_clients)>=4:
                    _,old=self._http_clients.popitem();await old.aclose()
                self._http_clients[url]=self._new_client()
            yield self._http_clients[url]

    async def json(self, path, payload=None):
        async with self.client() as client:
            r = await (client.get(path) if payload is None else client.post(path,json=payload))
            r.raise_for_status()
            return r.json()

    async def status(self):
        observed = self.process
        owned = self.process is not None and self.process.poll() is None
        exit_code = self.process.poll() if self.process and not self.stopped else None
        result = {'state':'starting' if owned else 'error' if exit_code is not None else 'disconnected',
                  'economy':owned and getattr(self, 'economy', False), 'exit_code':exit_code,'uptime':time.monotonic()-self.started if owned and self.started else None,
                  'connected':False,'owned':owned,'pid':self.process.pid if owned else None,
                  'active_path':self.active_path if owned else None,'launch_profile':self.launch_profile if owned else None}
        try:
            async with self.client() as client:
                paths = ['/api/extra/version','/api/v1/model','/api/extra/true_max_context_length']
                responses = await asyncio.gather(*(client.get(p,timeout=2) for p in paths))
                for r in responses:
                    r.raise_for_status()
                caps, model, ctx = [r.json() for r in responses]
            if owned and observed is self.process and self.ready_process is not observed:
                self.ready_process = observed
                self.last_activity = time.monotonic()
            self.kind = 'central' if caps.get('result') == 'CentralEngine' else 'koboldcpp'
            result.update(connected=True,state='ready',kind=self.kind,capabilities=caps,model=model.get('result'),context=ctx.get('value'),vision=False,tools=False)
            if self.kind=='central':
                try:
                    props=await self.json('/props')
                    if not isinstance(props,dict):raise ValueError('Propriedades inválidas')
                    result['vision']=(props.get('modalities') or {}).get('vision') is True
                    result['tools']=(props.get('chat_template_caps') or {}).get('supports_tools') is True
                except (httpx.HTTPError,ValueError,TypeError):pass
        except (httpx.HTTPError,ValueError,KeyError) as e:
            result['error'] = 'Motor indisponível: '+str(e)
        return result

    def start(self, model, profile):
        if self.process and self.process.poll() is None:
            raise ValueError('Pare o motor atual antes de trocar de modelo')
        settings = self.store.get('settings',{})
        if urlsplit(self.url).hostname == '::1':
            raise ValueError('Para iniciar o motor gerenciado, use 127.0.0.1 na conexão')
        port = urlsplit(self.url).port
        cmd = build_command(settings.get('executable','') or bundled_engine(), model, profile, port)
        with socket.socket() as probe:
            if os.name == 'nt':
                probe.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            else:
                probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            try:
                probe.bind(('127.0.0.1',port))
            except OSError:
                raise ValueError('Porta ocupada. Conecte ao motor existente ou configure outra porta.')
        if self.log_handle:
            self.log_handle.close()
        self.ready_process = None
        self.economy = False
        self.idle_minutes = 0
        self.log_handle = open(self.store.directory/'engine.log','ab',buffering=0)
        try:
            self.process = subprocess.Popen(cmd,stdout=self.log_handle,stderr=subprocess.STDOUT,
                                            stdin=subprocess.DEVNULL,shell=False,cwd=str(Path(cmd[0]).parent),
                                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            self.log_handle.close()
            self.log_handle = None
            raise
        self.active_path = str(Path(model).resolve())
        self.launch_profile = profile.model_dump()
        self.started = time.monotonic()
        self.stopped = False
        return {'pid':self.process.pid,'state':'iniciando','command':cmd}

    def stop(self):
        self.stopped = True
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        if self.log_handle:
            self.log_handle.close()
            self.log_handle = None
        self.active_path = None
        self.launch_profile = None

    async def abort(self):
        if not self.request_key:
            return {'interrupted':False}
        self.cancelled = True
        self.abort_event.set()
        if self.kind == 'central':
            self.abort_event.set()
            return {'interrupted':True,'method':'disconnect'}
        return await self.json('/api/extra/abort',{'genkey':self.request_key})

    async def thinking_control(self):
        if self.kind != 'central':
            return None
        try:
            props = await self.json('/props')
            template = props.get('chat_template')
            if not isinstance(template,str):
                return None
            caps = props.get('chat_template_caps',{})
            return ('enable_thinking' in template or 'reasoning_effort' in template
                    or caps.get('supports_reasoning_effort') is True)
        except (httpx.HTTPError,ValueError):
            return None

    async def prepare(self, messages, profile, tools=None, allow_overflow=False):
        status = await self.status()
        if not status['connected'] or not status.get('context'):
            raise ValueError('Conecte um motor com modelo carregado antes de gerar')
        payload = {'messages':messages,'temperature':profile.temperature,'top_p':profile.top_p,
                   'top_k':profile.top_k,'min_p':profile.min_p,'rep_pen':profile.repetition_penalty,
                   'stream':True,'stream_options':{'include_usage':True}}
        if tools:
            payload['tools']=tools
            payload['tool_choice']='auto'
        if any(isinstance(m.get('content'),list) and any(p.get('type')=='image_url' for p in m['content']) for m in messages) and not status.get('vision'):
            raise ValueError('O modelo carregado não aceita imagens. Configure um modelo de visão e seu projetor mmproj compatível, ou remova as imagens.')
        thinking = thinking_value(profile)
        support = await self.thinking_control() if thinking != 'default' else None
        warning = None
        applied = 'default'
        if thinking != 'default':
            if not status.get('capabilities',{}).get('jinja'):
                raise ValueError('Thinking explícito exige um motor com Jinja habilitado e template compatível.')
            if support is False:
                if thinking == 'on':
                    raise ValueError('O template carregado não declara controle de thinking. Use Personalizado com Pensamento padrão ou um modelo/template compatível.')
                warning = 'O template carregado não declara controle de thinking. A geração seguirá o padrão do modelo; o modo Rápido não garante aceleração.'
            else:
                payload['chat_template_kwargs'] = {'enable_thinking':thinking == 'on'}
                payload['reasoning_effort'] = 'none' if thinking == 'off' else 'high'
                applied = thinking
                if support is None:
                    warning = 'Não foi possível verificar o controle de thinking do template. Parâmetro enviado; efeito não confirmado.'
        if self.kind == 'central':
            payload['repeat_penalty'] = payload.pop('rep_pen')
            payload['cache_prompt'] = profile.prompt_cache
        tokens = await self.json('/api/extra/tokencount',payload)
        occupied = tokens.get('value',-1)
        if not isinstance(occupied,int) or occupied < 0:
            raise ValueError('Motor não forneceu contagem válida; geração não iniciada')
        context = min(int(status['context']),profile.context)
        # KoboldCpp reserva 20%/35% da janela para entrada (generate / calculate_min_remain_hardlimit).
        reserve = max(min(context-4,16),int(context*(.2 if occupied < context*.25 else .35)))
        reserve = 0 if self.kind == 'central' else reserve
        effective = min(profile.max_output,context-occupied-8,context-reserve)
        if effective < 1 and not allow_overflow:
            raise ValueError('Contexto esgotado. Reduza o histórico ou reinicie com contexto maior.')
        payload.update(max_tokens=max(0,effective),max_context_length=context)
        return payload, {'requested_output':profile.max_output,'effective_output':max(0,effective),
                         'allocated_context':status['context'],'request_context':context,'occupied_context':occupied,
                         'thinking_requested':thinking,'thinking_applied':applied,'thinking_template_control':support,'thinking_confirmed':False,
                         'warning':warning,
                         'model':status.get('model')}

    async def _read_stream(self, payload):
        async with self.client() as client:
            async with client.stream('POST','/v1/chat/completions',json=payload) as response:
                response.raise_for_status()
                data = []
                async for line in response.aiter_lines():
                    if line.startswith('data:'):
                        data.append(line[5:].lstrip())
                    elif not line and data:
                        raw = '\n'.join(data)
                        data = []
                        if raw == '[DONE]':
                            return
                        yield json.loads(raw)
                if data and '\n'.join(data) != '[DONE]':
                    yield json.loads('\n'.join(data))

    def stream(self, payload):
        return self.cancellable(self._read_stream(payload))

    async def cancellable(self, source):
        iterator = source.__aiter__()
        cancelled = asyncio.create_task(self.abort_event.wait())
        pending = None
        try:
            while True:
                pending = asyncio.create_task(anext(iterator))
                done, _ = await asyncio.wait([pending,cancelled],return_when=asyncio.FIRST_COMPLETED)
                if cancelled in done:
                    break
                try:
                    yield pending.result()
                except StopAsyncIteration:
                    break
        finally:
            cancelled.cancel()
            if pending is not None:
                pending.cancel()
            await asyncio.gather(cancelled,*([pending] if pending is not None else []),return_exceptions=True)
            await iterator.aclose()
