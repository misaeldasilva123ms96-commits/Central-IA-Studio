import argparse
import multiprocessing
import os
from pathlib import Path
import socket
import sqlite3
import sys
import threading
import time


def main():
    # A frozen extraction worker must exit through freeze_support before loading
    # FastAPI, opening the database, taking its lock or starting another UI.
    multiprocessing.freeze_support()
    if sys.argv[1:] == ['--attachment-worker']:
        from backend.attachments import attachment_worker
        return attachment_worker(sys.stdin.buffer, sys.stdout.buffer)
    from backend.runtime import build_info
    p=argparse.ArgumentParser(description='Central IA Studio — IA local Windows')
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--setup-library',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--desktop',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--no-browser',action='store_true')
    paths=p.add_mutually_exclusive_group()
    paths.add_argument('--data-dir')
    paths.add_argument('--portable',action='store_true',help='Dados em data junto ao EXE; exige escrita.')
    p.add_argument('--migrate-from',help='Copiar uma base antiga para um destino vazio, sem apagar a origem.')
    p.add_argument('--version',action='store_true')
    p.add_argument('--media-diagnostic',action='store_true',help='Pré-diagnóstico multimídia offline, sem abrir o aplicativo.')
    p.add_argument('--media-engine',help='Executável de confiança a consultar com --help e --list-devices.')
    p.add_argument('--allow-engine-execution',action='store_true',help='Autorizar a execução do motor selecionado no diagnóstico.')
    p.add_argument('--media-report',help='Salvar o diagnóstico JSON em um arquivo novo, sem sobrescrever.')
    args=p.parse_args()
    try:
        build=build_info()
        if args.setup_library:
            from backend.setup_library import main as prepare_library
            return prepare_library()
        if args.version:
            import json
            print(json.dumps(build,ensure_ascii=False));return 0
        if args.media_diagnostic:
            import json
            from backend.media_diagnostics import preflight
            from backend.runtime import executable_directory
            if args.migrate_from:raise ValueError('O pré-diagnóstico não realiza migração de dados.')
            directory=Path(args.data_dir) if args.data_dir else executable_directory()
            report=preflight(directory,executable=args.media_engine,allow_execution=args.allow_engine_execution)
            report['build']=build
            if args.media_report:
                with Path(args.media_report).open('x',encoding='utf-8') as output:json.dump(report,output,ensure_ascii=False,indent=2)
            print(json.dumps(report,ensure_ascii=True));return 0
        if args.media_engine or args.allow_engine_execution or args.media_report:
            raise ValueError('As opções multimídia exigem --media-diagnostic.')
        if not 1<=args.port<=65535:raise ValueError('Porta inválida. Use um número de 1 a 65535.')
        sock=socket.socket()
        if os.name=='nt':sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        else:sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        try:sock.bind(('127.0.0.1',0 if args.desktop else args.port))
        except OSError as error:
            sock.close();raise ValueError(f'Porta {args.port} ocupada. Feche a outra instância ou use --port com outra porta.') from error
        try:
            args.port=sock.getsockname()[1]
            from backend.data_paths import resolve_data,DataLock
            from backend.process_guard import install_process_guard
            data,report=resolve_data(args.data_dir,args.portable,args.migrate_from)
            with DataLock(data):
                protection=install_process_guard(build['distribution']=='onefile')
                import uvicorn
                from backend.app import create_app
                app=create_app(data)
                app.state.runtime_details={'portable':args.portable,'migration':report,'process_guard':protection}
                config=uvicorn.Config(app,host='127.0.0.1',port=args.port,log_level='info',access_log=False)
                server=uvicorn.Server(config)
                app.state.request_shutdown=lambda:setattr(server,'should_exit',True)
                done=threading.Event()
                if args.desktop:
                    import secrets
                    app.state.desktop_session = secrets.token_hex(32)
                    def watch_window():
                        if os.name == 'nt':
                            # Do not hold a synchronous ReadFile open on the process
                            # standard handle while Windows starts a child process.
                            import ctypes
                            import msvcrt
                            from ctypes import wintypes
                            peek = ctypes.WinDLL('kernel32', use_last_error=True).PeekNamedPipe
                            peek.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                                             ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
                            peek.restype = wintypes.BOOL
                            handle = msvcrt.get_osfhandle(sys.stdin.fileno())
                            available = wintypes.DWORD()
                            while not done.wait(.2):
                                if not peek(handle,None,0,None,ctypes.byref(available),None) or available.value:
                                    break
                        else:
                            sys.stdin.buffer.read(1)
                        server.should_exit=True
                    threading.Thread(target=watch_window,name='central-window',daemon=True).start()
                    def report_ready():
                        while not done.wait(.05):
                            if server.started:
                                print(args.port,app.state.desktop_session,flush=True)
                                return
                    threading.Thread(target=report_ready,name='central-ready',daemon=True).start()
                elif not args.no_browser:
                    def open_ready():
                        import webbrowser
                        for _ in range(1800):
                            if done.wait(.05):return
                            if server.started:
                                webbrowser.open(f'http://127.0.0.1:{args.port}');return
                    threading.Thread(target=open_ready,name='central-browser',daemon=True).start()
                if not args.desktop:
                    print(f"Central IA Studio {build['version']} · {build['commit'][:12]} · {build['distribution']}")
                    print('Dados persistentes: '+str(data),flush=True)
                    if report.get('notice'):print(report['notice'],flush=True)
                try:server.run(sockets=[sock])
                finally:done.set()
                if args.desktop and getattr(app.state,'apply_update',False):return 42
        finally:sock.close()
        return 0
    except (OSError,ValueError,sqlite3.Error) as error:
        detail=('Não foi possível abrir ou atualizar a base SQLite. Verifique a permissão de escrita da pasta e do banco ou use --data-dir em uma pasta gravável. Os dados foram preservados. Diagnóstico: '+str(error)) if isinstance(error,sqlite3.Error) else str(error)
        print('Não foi possível iniciar o Central IA Studio: '+detail,file=sys.stderr,flush=True)
        if os.name=='nt' and not args.no_browser and sys.stdin.isatty():
            try:input('Pressione Enter para fechar. Seus dados foram preservados. ')
            except (EOFError,KeyboardInterrupt):pass
        return 2


if __name__=='__main__':sys.exit(main())
