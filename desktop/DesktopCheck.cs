using System;
using System.Diagnostics;
using System.IO;
using System.Threading.Tasks;
using Microsoft.Web.WebView2.Core;

internal sealed partial class Studio
{
    private readonly bool verify;
    private string verificationData;

    private static async Task WaitFor(CoreWebView2 core, string test, int seconds, string label)
    {
        var timer = Stopwatch.StartNew();
        while (timer.Elapsed.TotalSeconds < seconds)
        {
            if (await core.ExecuteScriptAsync(test) == "true") return;
            await Task.Delay(100);
        }
        throw new TimeoutException("Não foi possível verificar " + label);
    }

    private async Task CheckDesktop(CoreWebView2 core)
    {
        // ExecuteScriptAsync serializes a Promise as an empty object. Poll for completion.
        await core.ExecuteScriptAsync(@"(async () => {
            for (let i = 0; i < 120; i++) {
                const e = await (await fetch('/api/engine')).json();
                if (e.connected && e.owned && e.kind === 'central' &&
                    e.active_path.toLowerCase().endsWith('qwen2.5-0.5b-instruct-q4_k_m.gguf')) {
                    window.testEngine = true;
                    return;
                }
                await new Promise(resolve => setTimeout(resolve, 500));
            }
        })()");
        await WaitFor(core, "window.testEngine && !!document.querySelector('.connection.online')", 65, "o motor local");
        if (verify)
        {
            await core.ExecuteScriptAsync(@"(async () => {
                const info = await (await fetch('/api/bootstrap')).json();
                const post = (path, data) => fetch('/api/' + path, {
                    method:'POST', headers:{'Content-Type':'application/json','X-Central-Token':info.token},
                    body:JSON.stringify(data)
                });
                const chat = await (await post('conversations', {})).json();
                const stream = await post('generate', {
                    conversation:chat.id, content:'Responda em português com uma frase curta sobre o céu.',
                    profile:{temperature:0, max_output:32}
                });
                const events = await stream.text();
                const messages = await (await fetch('/api/conversations/' + chat.id)).json();
                const last = messages.at(-1);
                window.verifyChat = stream.ok && events.includes('event: delta') &&
                    events.includes('event: done') && !events.includes('event: error') &&
                    last.role === 'assistant' && !!last.content.trim() && last.stats.generated_tokens > 0;
            })().catch(() => {window.verifyChat = false;})");
            await WaitFor(core, "window.verifyChat", 45, "a resposta do modelo inicial");
            return;
        }

        var folder = Environment.GetEnvironmentVariable("CENTRAL_SMOKE_OUTPUT");
        if (Environment.GetEnvironmentVariable("GITHUB_ACTIONS") != "true" || string.IsNullOrEmpty(folder))
            throw new InvalidOperationException("O teste de interação exige o perfil descartável do CI.");
        Action<string> mark = name => File.WriteAllText(Path.Combine(folder, name), "ok");
        mark("engine");
        await Task.Delay(62000);
        if (Environment.GetEnvironmentVariable("CENTRAL_SMOKE_ATTEMPT") == "2")
            await WaitFor(core, "[...document.querySelectorAll('.history-title')].some(b => b.title.startsWith('Explique **em português**'))", 5, "o histórico após reinstalar");
        mark("chat");
        await core.ExecuteScriptAsync(Workflow);
        var timer = Stopwatch.StartNew();
        while (timer.Elapsed.TotalSeconds < 165)
        {
            var result = await core.ExecuteScriptAsync("window.desktopTest || null");
            if (result != "null")
            {
                if (result == null || !result.StartsWith("{")) throw new IOException("Falha na janela: " + result);
                File.WriteAllText(Path.Combine(folder, "ui.json"), result);
                break;
            }
            await Task.Delay(100);
        }
        if (!File.Exists(Path.Combine(folder, "ui.json"))) throw new TimeoutException("Teste da interface");
        var width = await core.ExecuteScriptAsync("window.innerWidth");
        Width = Width > 900 ? 700 : 1150;
        await WaitFor(core, "window.innerWidth !== " + width + " && !!document.querySelector('.app-shell')", 5, "redimensionamento");
        mark("closing");
    }

    private const string Workflow = @"
    (async () => {
        let stage = 'composer';
        const q = s => document.querySelector(s);
        const named = (s, text) => [...document.querySelectorAll(s)].find(b => b.textContent.trim() === text);
        const wait = async (f, limit = 10000) => {
            const start = performance.now();
            while (!f()) {
                if (performance.now() - start > limit) throw Error('timeout');
                await new Promise(r => setTimeout(r, 30));
            }
            return f();
        };
        const click = async (s, text) => (await wait(() => text ? named(s,text) : q(s))).click();
        const send = async text => {
            const field = q('.chat-host:not([hidden]) .composer textarea');
            Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(field,text);
            field.dispatchEvent(new Event('input',{bubbles:true}));
            await click('.chat-host:not([hidden]) .send-button:enabled');
        };
        try {
            const report = {};
            const prompt = 'Explique **em português** em três frases por que o céu é azul.';
            const done = '.chat-host:not([hidden]) .assistant:not(.live) .generation-details footer';
            const answer = '.chat-host:not([hidden]) .assistant:not(.live) .message-answer';
            const t = performance.now();
            const sizes = new Set();
            const observer = new MutationObserver(() => {
                const text = q('.assistant.live .message-answer')?.textContent;
                if (text) sizes.add(text.length);
            });
            observer.observe(q('.messages'),{subtree:true,childList:true,characterData:true});
            await send(prompt);
            stage = 'streaming';
            await wait(() => q(done) && q(answer)?.textContent.trim(), 55000);
            observer.disconnect();
            report.chatMs = performance.now() - t;
            report.distinctLiveLengths = sizes.size;
            if (!sizes.size || !q('.user-bubble strong') || !/\d+ tokens/.test(q(done).textContent))
                throw Error('sem resposta incremental, tokens ou Markdown');
            const text = q(answer).textContent;
            report.characters = text.length;
            report.stats = q(done).textContent;
            stage = 'history';
            await click('.new-chat:enabled');
            await wait(() => !q(answer));
            await click('.history-title:enabled');
            await wait(() => q(answer)?.textContent === text);
            stage = 'export';
            await click('.adjustments-button');
            const link = await wait(() => q('.export-actions a'));
            const download = await fetch(link.href);
            if (!download.ok || !(await download.text()).includes('em português')) throw Error('Markdown');
            await click('.session-dialog .dialog-heading button');
            stage = 'cancel';
            await click('.new-chat:enabled');
            await wait(() => !q(answer));
            await send('Liste por extenso os números de um a cem, um por linha.');
            await wait(() => q('.assistant.live .message-answer')?.textContent.trim(), 15000);
            await click('.stop-button');
            await wait(() => q(done)?.textContent.includes('interrompida'));
            stage = 'attachments: composer';
            await wait(() => q('.chat-host:not([hidden]) textarea[aria-label=Mensagem]:enabled'));
            const host = q('.chat-host:not([hidden])');
            const attachment = selector => host.querySelector('.attachments ' + selector);
            const uploaded = test => {
                const failed = attachment('.attachment-error small');
                if (failed) throw Error(failed.textContent.slice(0,180));
                return test();
            };
            stage = 'attachments: source';
            const transfer = new DataTransfer();
            const source = await fetch('/central-mark.png');
            if (!source.ok) throw Error('PNG ' + source.status);
            const png = await source.arrayBuffer();
            transfer.items.add(new File([png], 'studio.png', {type:'image/png'}));
            // One-page blank PDF. Exercises parsing and the no-text warning.
            const pdf = Uint8Array.from(atob('JVBERi0xLjMKJeLjz9MKMSAwIG9iago8PAovUHJvZHVjZXIgKHB5cGRmKQo+PgplbmRvYmoKMiAwIG9iago8PAovVHlwZSAvUGFnZXMKL0NvdW50IDEKL0tpZHMgWyA0IDAgUiBdCj4+CmVuZG9iagozIDAgb2JqCjw8Ci9UeXBlIC9DYXRhbG9nCi9QYWdlcyAyIDAgUgo+PgplbmRvYmoKNCAwIG9iago8PAovVHlwZSAvUGFnZQovUmVzb3VyY2VzIDw8Cj4+Ci9NZWRpYUJveCBbIDAuMCAwLjAgMjAwIDIwMCBdCi9QYXJlbnQgMiAwIFIKPj4KZW5kb2JqCnhyZWYKMCA1CjAwMDAwMDAwMDAgNjU1MzUgZiAKMDAwMDAwMDAxNSAwMDAwMCBuIAowMDAwMDAwMDU0IDAwMDAwIG4gCjAwMDAwMDAxMTMgMDAwMDAgbiAKMDAwMDAwMDE2MiAwMDAwMCBuIAp0cmFpbGVyCjw8Ci9TaXplIDUKL1Jvb3QgMyAwIFIKL0luZm8gMSAwIFIKPj4Kc3RhcnR4cmVmCjI1NgolJUVPRgo='), c => c.charCodeAt(0));
            transfer.items.add(new File([pdf], 'teste.pdf', {type:'application/pdf'}));
            const input = host.querySelector('input[type=file]');
            input.files = transfer.files;
            if(input.files.length !== 2) throw Error('FileList');
            input.dispatchEvent(new Event('change',{bubbles:true}));
            stage = 'attachments: receive pair';
            await wait(() => host.querySelectorAll('.attachments .attachment').length === 2);
            stage = 'attachments: PNG upload';
            const preview = await wait(() => uploaded(() => attachment('img')), 35000);
            stage = 'attachments: PNG preview';
            await preview.decode();
            if (!preview.naturalWidth) throw Error('zero width');
            stage = 'attachments: PDF extraction';
            await wait(() => uploaded(() => host.querySelector('.attachments')?.textContent.includes('PDF sem texto')), 35000);
            report.previewWidth = preview.naturalWidth;
            stage = 'theme';
            const initial = document.documentElement.dataset.theme;
            await click('.sidebar-account');
            await click('.sidebar-settings-menu button:last-child');
            await wait(() => document.documentElement.dataset.theme !== initial);
            stage = 'settings';
            await click('.sidebar-account');
            await click('.sidebar-settings-menu button','Configurações');
            await wait(() => q('main h1')?.textContent === 'Configurações' && q('.page'));
            stage = 'agent';
            await click('nav button','Agente');
            await click('.agent-module .project-trigger');
            await click('.folder-picker .primary:enabled');
            await wait(() => !q('.folder-picker'));
            stage = 'extensions';
            await click('nav button','Plugins e Habilidades');
            await wait(() => q('.extension-icon.plugin'));
            await click('.catalog-tabs button','Habilidades');
            await wait(() => q('.extension-icon.skill'));
            await click('.catalog-tabs button','Conexões MCP');
            await wait(() => q('.mcp-panel'));
            stage = 'gallery';
            await click('nav button','Studio Multimídia');
            await click('.media-tabs button','Galeria');
            await wait(() => q('.media-gallery') && q('input[placeholder*=galeria]'));
            report.checks = ['streamedResponse','markdown','historyReload','markdownExportFetch',
                'cancel','pngUploadPreview','blankPdfUpload','theme','settingsPanel',
                'agentFolderPicker','pluginCatalog','skillCatalog','mcpPanel','galleryPanel'];
            window.desktopTest = report;
        } catch (e) { window.desktopTest = stage + ': ' + e.name + ' ' + e.message.slice(0,180); }
    })()";
}
