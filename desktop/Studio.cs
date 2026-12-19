using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed class Studio : Form
{
    private readonly WebView2 view = new WebView2 { Dock = DockStyle.Fill };
    private readonly Label status = new Label {
        Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter,
        BackColor = Color.FromArgb(30, 30, 30), ForeColor = Color.White,
        Text = "Central IA Studio\n\nIniciando o serviço local…"
    };
    private readonly Process server = new Process();
    private readonly bool smoke;
    private bool started;
    private bool ready;
    private bool closing;
    private const string WindowKey = @"HKEY_CURRENT_USER\Software\CentralIAStudio\Desktop";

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
        Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        MinimumSize = new Size(600, 400);
        Size = new Size(1280, 840);
        StartPosition = FormStartPosition.CenterScreen;
        if (!smoke) WindowPlacement(false);
        Controls.Add(view);
        Controls.Add(status);
        status.BringToFront();
        Shown += async (sender, e) => await StartStudio();
        FormClosing += (sender, e) => {
            closing = true;
            if (!smoke && ready) WindowPlacement(true);
        };
        FormClosed += (sender, e) => StopStudio();
    }

    private void WindowPlacement(bool save)
    {
        // A missing display, an invalid setting or a locked registry must not block launch.
        try
        {
            if (save)
            {
                var b = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds;
                Registry.SetValue(WindowKey, "Bounds",
                    new[] { b.X.ToString(), b.Y.ToString(), b.Width.ToString(), b.Height.ToString(),
                            WindowState == FormWindowState.Maximized ? "1" : "0" }, RegistryValueKind.MultiString);
                return;
            }
            var values = Registry.GetValue(WindowKey, "Bounds", null) as string[];
            int x, y, w, h;
            if (values == null || values.Length != 5 ||
                !int.TryParse(values[0], out x) || !int.TryParse(values[1], out y) ||
                !int.TryParse(values[2], out w) || !int.TryParse(values[3], out h) ||
                w < MinimumSize.Width || h < MinimumSize.Height) return;
            var area = Screen.FromPoint(new Point(x, y)).WorkingArea;
            if (!area.Contains(x, y) || area.Right - x < MinimumSize.Width ||
                area.Bottom - y < MinimumSize.Height) return;
            StartPosition = FormStartPosition.Manual;
            Bounds = new Rectangle(x, y, Math.Min(w, area.Right - x), Math.Min(h, area.Bottom - y));
            if (values[4] == "1") WindowState = FormWindowState.Maximized;
        }
        catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException ||
                                   ex is System.Security.SecurityException) { }
    }

    private void StopStudio()
    {
        try
        {
            if (started && !server.HasExited)
            {
                try { server.StandardInput.Close(); }
                catch (IOException) { } // The service may already have closed its pipe.
                if (!server.WaitForExit(30000))
                {
                    ready = false;
                    server.Kill();
                    server.WaitForExit(5000);
                }
            }
        }
        catch (InvalidOperationException) { } // Process exited during shutdown.
        catch (System.ComponentModel.Win32Exception) { ready = false; }
        finally { server.Dispose(); }
    }

    // Drain both pipes continuously. Never retain complete logs or expose the handshake.
    private static async Task<string> Drain(StreamReader stream, bool keepTail)
    {
        var buffer = new char[2048];
        var tail = new StringBuilder();
        try
        {
            int n;
            while ((n = await stream.ReadAsync(buffer, 0, buffer.Length).ConfigureAwait(false)) > 0)
            {
                if (!keepTail) continue;
                tail.Append(buffer, 0, n);
                if (tail.Length > 2048) tail.Remove(0, tail.Length - 2048);
            }
        }
        catch (IOException) { }
        catch (ObjectDisposedException) { }
        return tail.ToString().Trim();
    }

    private static void OpenExternal(string url)
    {
        Uri target;
        if (!Uri.TryCreate(url, UriKind.Absolute, out target) || target.IsLoopback ||
            target.UserInfo.Length != 0 || (target.Scheme != "https" && target.Scheme != "http")) return;
        try { Process.Start(new ProcessStartInfo(target.AbsoluteUri) { UseShellExecute = true }); }
        catch (System.ComponentModel.Win32Exception)
        {
            MessageBox.Show("Não foi possível abrir o navegador padrão.", "Central IA Studio");
        }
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
            server.StartInfo.StandardOutputEncoding = Encoding.UTF8;
            server.StartInfo.StandardErrorEncoding = Encoding.UTF8;
            started = server.Start();
            var errors = Drain(server.StandardError, true);
            var line = server.StandardOutput.ReadLineAsync();
            if (await Task.WhenAny(line, Task.Delay(120000)) != line)
                throw new TimeoutException("O serviço local demorou para iniciar.");
            if (closing) return;
            var fields = (await line ?? "").Split(' ');
            int port;
            if (fields.Length != 2 || !int.TryParse(fields[0], out port) || port < 1 || port > 65535 ||
                !Regex.IsMatch(fields[1], "^[0-9a-fA-F]{64}$"))
            {
                var detail = await Task.WhenAny(errors, Task.Delay(2000)) == errors ? await errors : "";
                throw new IOException("Falha ao iniciar o serviço local. " + detail);
            }
            _ = Drain(server.StandardOutput, false);
            var origin = new Uri("http://127.0.0.1:" + port);
            status.Text = "Central IA Studio\n\nServiço pronto. Preparando o WebView2…";
            var folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                      "CentralIAStudio-WebView2");
            var environment = await CoreWebView2Environment.CreateAsync(null, folder);
            if (closing) return;
            var options = environment.CreateCoreWebView2ControllerOptions();
            options.ProfileName = "Studio" + Guid.NewGuid().ToString("N");
            options.IsInPrivateModeEnabled = true;
            await view.EnsureCoreWebView2Async(environment, options);
            if (closing) return;
            var core = view.CoreWebView2;
            // Cookies ignore port boundaries. Isolate this private profile and disallow
            // loopback requests to other services, even for subresources.
            core.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All);
            core.WebResourceRequested += (sender, e) => {
                Uri target;
                if (Uri.TryCreate(e.Request.Uri, UriKind.Absolute, out target) && target.IsLoopback &&
                    target.GetLeftPart(UriPartial.Authority) != origin.GetLeftPart(UriPartial.Authority))
                    e.Response = environment.CreateWebResourceResponse(null, 403, "Forbidden", "");
            };
            var cookies = core.CookieManager;
            var cookie = cookies.CreateCookie("central_desktop", fields[1], origin.Host, "/");
            cookie.IsHttpOnly = true;
            cookie.SameSite = CoreWebView2CookieSameSiteKind.Strict;
            cookies.AddOrUpdateCookie(cookie);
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
            status.Text = "Central IA Studio\n\nCarregando a interface…";
            core.Navigate(origin.AbsoluteUri);
            for (int i = 0; i < 300 && !closing; i++)
            {
                await Task.Delay(200);
                if (closing) return;
                if (server.HasExited) throw new IOException("O serviço local encerrou durante a inicialização.");
                if (await core.ExecuteScriptAsync("!!document.querySelector('.app-shell')") == "true")
                {
                    if (closing) return;
                    status.Hide();
                    ready = true;
                    if (smoke)
                    {
                        File.WriteAllText(Path.Combine(Path.GetTempPath(), "central-desktop-ready.txt"), "ready");
                        await Task.Delay(2000);
                    }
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
            if (closing) return;
            ready = false;
            if (!smoke) MessageBox.Show(ex.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
            else File.WriteAllText(Path.Combine(Path.GetTempPath(), "central-desktop-smoke.log"), ex.ToString());
        }
        if (!closing) Close();
    }
}
