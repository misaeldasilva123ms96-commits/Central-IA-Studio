using System;
using System.Diagnostics;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed class Studio : Form
{
    private readonly WebView2 view = new WebView2 { Dock = DockStyle.Fill };
    private readonly Process server = new Process();
    private readonly bool smoke;
    private bool started;
    private bool ready;
    private bool closing;

    [STAThread]
    private static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        using (var studio = new Studio(Array.IndexOf(args, "--smoke") >= 0))
        {
            Application.Run(studio);
            return studio.ready ? 0 : 1;
        }
    }

    private Studio(bool test)
    {
        smoke = test;
        Text = "Central IA Studio";
        Width = 1280;
        Height = 840;
        StartPosition = FormStartPosition.CenterScreen;
        Controls.Add(view);
        Shown += async (sender, e) => await StartStudio();
        FormClosing += (sender, e) => closing = true;
        FormClosed += (sender, e) => {
            if (started && !server.HasExited)
            {
                server.StandardInput.Close();
                if (!server.WaitForExit(30000)) server.Kill();
            }
            server.Dispose();
        };
    }

    private static void OpenExternal(string url)
    {
        Uri target;
        if (Uri.TryCreate(url, UriKind.Absolute, out target) &&
            (target.Scheme == "https" || target.Scheme == "http"))
            Process.Start(new ProcessStartInfo(target.AbsoluteUri) { UseShellExecute = true });
    }

    private async Task StartStudio()
    {
        try
        {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            server.StartInfo = new ProcessStartInfo(Path.Combine(root, "CentralIAStudio.exe"), "--desktop --no-browser") {
                WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true
            };
            server.StartInfo.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            server.StartInfo.StandardOutputEncoding = System.Text.Encoding.UTF8;
            server.StartInfo.StandardErrorEncoding = System.Text.Encoding.UTF8;
            started = server.Start();
            var errors = server.StandardError.ReadToEndAsync();
            var line = server.StandardOutput.ReadLineAsync();
            if (await Task.WhenAny(line, Task.Delay(90000)) != line)
                throw new TimeoutException("O serviço local demorou para iniciar.");
            if (closing) return;
            int port;
            if (!int.TryParse(await line, out port) || port < 1 || port > 65535)
                throw new IOException(server.WaitForExit(2000) ? await errors : "Falha ao iniciar o serviço local.");
            var output = server.StandardOutput.ReadToEndAsync();
            var origin = new Uri("http://127.0.0.1:" + port);
            var profile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                       "CentralIAStudio-WebView2");
            var environment = await CoreWebView2Environment.CreateAsync(null, profile);
            if (closing) return;
            await view.EnsureCoreWebView2Async(environment);
            if (closing) return;
            var core = view.CoreWebView2;
            core.NavigationStarting += (sender, e) => {
                Uri target;
                if (!Uri.TryCreate(e.Uri, UriKind.Absolute, out target) ||
                    target.GetLeftPart(UriPartial.Authority) != origin.GetLeftPart(UriPartial.Authority))
                {
                    e.Cancel = true;
                    if (e.IsUserInitiated) OpenExternal(e.Uri);
                }
            };
            core.NewWindowRequested += (sender, e) => {
                e.Handled = true;
                if (e.IsUserInitiated) OpenExternal(e.Uri);
            };
            core.Navigate(origin.AbsoluteUri);
            for (int i = 0; i < 300 && !closing; i++)
            {
                await Task.Delay(200);
                if (closing) return;
                if (server.HasExited) throw new IOException("O serviço local encerrou durante a inicialização.");
                if (await core.ExecuteScriptAsync("!!document.querySelector('.app-shell')") == "true")
                {
                    ready = true;
                    break;
                }
            }
            if (closing) return;
            if (!ready) throw new IOException("A interface do Studio não carregou.");
            if (!smoke)
                while (!closing && !server.HasExited) await Task.Delay(500);
        }
        catch (Exception ex)
        {
            if (!closing && !smoke) MessageBox.Show(ex.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
            if (smoke) File.WriteAllText(Path.Combine(Path.GetTempPath(), "central-desktop-smoke.log"), ex.ToString());
        }
        if (!closing) Close();
    }
}
