using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class LibraryWizard : Form
{
    private readonly TextBox path = new TextBox { Width = 480 };
    private readonly CheckBox image = new CheckBox { Text = "Imagens • Stable Diffusion 1.5 Q4 • até 1,57 GB", AutoSize = true };
    private readonly CheckBox video = new CheckBox { Text = "Vídeos • Wan 2.1 Q4 com encoder e VAE • até 4,73 GB", AutoSize = true };
    private readonly CheckBox consent = new CheckBox { Text = "Aceito as licenças selecionadas e autorizo os downloads da Hugging Face.", AutoSize = true };
    private readonly Label status = new Label { Width = 600, Height = 52 };
    private readonly ProgressBar progress = new ProgressBar { Width = 590 };
    private readonly Button start = new Button { Text = "Configurar biblioteca", AutoSize = true };
    private readonly Button pause = new Button { Text = "Pausar", Enabled = false, AutoSize = true };
    private readonly Button skip = new Button { Text = "Continuar sem configurar", AutoSize = true };
    private readonly Button browse = new Button { Text = "Escolher…", AutoSize = true };
    private Process service;
    private bool busy;

    public static int Run(string[] args)
    {
        using (var window = new LibraryWizard()) Application.Run(window);
        return 0;
    }

    private static FlowLayoutPanel Row(params Control[] controls)
    {
        var row = new FlowLayoutPanel { AutoSize = true, WrapContents = false };
        row.Controls.AddRange(controls);
        return row;
    }

    private static Button License(string text, string name)
    {
        var button = new Button { Text = text, AutoSize = true };
        button.Click += (sender, e) => {
            var file = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "starter", name);
            using (var dialog = new Form { Text = text, Width = 700, Height = 500 })
            {
                dialog.Controls.Add(new TextBox { Multiline = true, ReadOnly = true, Dock = DockStyle.Fill,
                    ScrollBars = ScrollBars.Vertical, Text = string.Join(Environment.NewLine, File.ReadAllLines(file)) });
                dialog.ShowDialog();
            }
        };
        return button;
    }

    private LibraryWizard()
    {
        Text = "Central IA Studio • Biblioteca opcional";
        StartPosition = FormStartPosition.CenterScreen;
        AutoScaleMode = AutoScaleMode.Dpi;
        AutoSize = true;
        AutoSizeMode = AutoSizeMode.GrowAndShrink;
        MaximizeBox = false;
        var panel = new FlowLayoutPanel { FlowDirection = FlowDirection.TopDown, WrapContents = false,
            Padding = new Padding(18), AutoSize = true };
        panel.Controls.AddRange(new Control[] {
            new Label { Width = 600, Height = 52, Text = "O chat Qwen já está incluído. Escolha uma pasta no SSD ou HD para seus modelos. Configurar adiciona esta pasta à biblioteca de texto e define o destino das próximas instalações de mídia. Arquivos existentes não serão movidos." },
            Row(path, browse), image, video,
            Row(License("Imagens • Open RAIL-M", "SD-LICENSE.txt"), License("Vídeo • Apache 2.0", "Qwen-LICENSE.txt")),
            consent, progress, status, Row(start, pause, skip)
        });
        Controls.Add(panel);
        path.Text = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "CentralIAStudio", "media", "models");
        path.ReadOnly = true;
        browse.Click += (sender,e) => {
            using (var chooser = new FolderBrowserDialog { Description = "Biblioteca local de modelos" })
                if (chooser.ShowDialog() == DialogResult.OK) { path.Text = chooser.SelectedPath; Detect(); }
        };
        skip.Click += (sender,e) => Close();
        start.Click += async (sender,e) => await Install();
        pause.Click += (sender,e) => {
            pause.Enabled = false;
            status.Text = "Pausando após a operação em andamento…";
            try { service.StandardInput.Close(); } catch (IOException) { }
        };
        FormClosing += (sender,e) => { if (busy) { e.Cancel = true; pause.PerformClick(); } };
        Detect();
    }

    private void Detect()
    {
        try {
            var drive = new DriveInfo(Path.GetPathRoot(path.Text));
            if (drive.DriveType != DriveType.Fixed) throw new IOException();
            int count = Directory.Exists(path.Text) ? Directory.GetFiles(path.Text, "*.gguf").Length : 0;
            status.Text = string.Format("{0} GGUF na pasta • {1:N1} GB livres em {2} • {3} processadores lógicos.\r\nOs pacotes selecionados serão verificados por SHA-256.", count, drive.AvailableFreeSpace / 1e9, drive.Name, Environment.ProcessorCount);
            start.Enabled = true;
        } catch (Exception) { start.Enabled = false; status.Text = "Escolha uma pasta acessível em disco local."; }
    }

    private async Task Install()
    {
        if ((image.Checked || video.Checked) && !consent.Checked)
        { status.Text = "Leia e aceite as licenças dos modelos selecionados."; return; }
        busy = true;
        start.Enabled = skip.Enabled = browse.Enabled = image.Enabled = video.Enabled = consent.Enabled = false;
        progress.Value = 0;
        try
        {
            var info = new ProcessStartInfo(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "CentralIAStudio.exe"), "--setup-library") {
                UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true,
                RedirectStandardOutput = true, StandardOutputEncoding = Encoding.UTF8
            };
            info.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            service = Process.Start(info);
            // The .NET Framework console code page need not support accented paths.
            var bytes = Encoding.UTF8.GetBytes(path.Text + "\n" + (image.Checked ? "sd15-q4 " : "") +
                (video.Checked ? "wan21-t2v-1.3b-q4" : "") + "\n" + (consent.Checked ? "ACCEPT\n" : ""));
            service.StandardInput.BaseStream.Write(bytes, 0, bytes.Length);
            service.StandardInput.BaseStream.Flush();
            pause.Enabled = true;
            status.Text = "Preparando biblioteca…";
            string line;
            while ((line = await service.StandardOutput.ReadLineAsync()) != null)
            {
                var parts = line.Split(new[] { '|' }, 2);
                int value;
                if (parts.Length != 2 || !int.TryParse(parts[0], out value)) continue;
                progress.Value = Math.Min(100, Math.Max(0, value));
                status.Text = progress.Value + "% • " + parts[1];
            }
            await Task.Run(() => service.WaitForExit());
            if (service.ExitCode == 0) { busy = false; Close(); return; }
            start.Text = service.ExitCode == 3 ? "Retomar" : "Tentar novamente";
            skip.Text = "Finalizar depois";
        }
        catch (Exception) { status.Text = "Não foi possível preparar a biblioteca. Tente novamente ou use o Studio."; }
        finally
        {
            if (service != null) service.Dispose();
            busy = false;
            if (!IsDisposed) {
                pause.Enabled = false;
                start.Enabled = skip.Enabled = browse.Enabled = image.Enabled = video.Enabled = consent.Enabled = true;
            }
        }
    }
}
