"""Local interactive ceremony. Never copy passwords to logs, arguments or the project."""
from pathlib import Path
import hashlib
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import BestAvailableEncryption, Encoding, PrivateFormat, load_pem_private_key


def verify(path, phrase, pub):
    restored = load_pem_private_key(path.read_bytes(), password=phrase)
    if not isinstance(restored, Ed25519PrivateKey) or restored.public_key().public_bytes_raw() != pub:
        raise ValueError('Chave divergente')
    challenge = os.urandom(64)
    restored.public_key().verify(restored.sign(challenge), challenge)


def create(home, backup, phrase):
    home, backup = home.resolve(strict=True), backup.resolve(strict=True)
    repo = Path(__file__).resolve().parents[1]
    for folder in (home, backup):
        if folder.is_relative_to(repo) or any((p/'.git').exists() for p in [folder,*folder.parents]):
            raise ValueError('Não use um repositório.')
    if backup.is_relative_to(home):
        raise ValueError('Escolha outra pasta.')
    public = home/'updates.pub'
    private = home/'updates.pem'
    if public.exists():
        raise ValueError('Já existe chave provisionada.')
    if not private.exists():
        key = Ed25519PrivateKey.generate()
        data = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, BestAvailableEncryption(phrase))
        with private.open('xb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    # Resume a failed backup without overwriting the primary or generating a new key.
    key = load_pem_private_key(private.read_bytes(), password=phrase)
    pub = key.public_key().public_bytes_raw()
    verify(private, phrase, pub)
    recovery = backup/('CentralIA-'+hashlib.sha256(pub).hexdigest()[:16]+'.pem')
    if not recovery.exists():
        with recovery.open('xb') as f:
            f.write(private.read_bytes())
            f.flush()
            os.fsync(f.fileno())
    if private.samefile(recovery):
        raise ValueError('A cópia deve ser independente.')
    verify(recovery, phrase, pub)
    with public.open('x',encoding='ascii') as out:
        out.write(pub.hex())


def main():
    home = Path(os.environ['LOCALAPPDATA'])/'CentralIA-Signing'
    win = tk.Tk()
    win.title('Central IA Studio • Chave de produção Ed25519')
    win.attributes('-topmost',True)
    box = ttk.Frame(win,padding=24)
    box.pack()
    ttk.Label(box,text='Assinatura de atualizações',font=('Segoe UI',15,'bold')).pack(anchor='w')
    ttk.Label(box,text='Use uma frase exclusiva de 24 a 200 caracteres. Guarde-a separadamente.\nA chave fica em %LOCALAPPDATA%\\CentralIA-Signing.\nEscolha uma cópia em mídia privada, de preferência externa e offline.\nEvite pastas sincronizadas ou compartilhadas.',padding=(0,12)).pack(anchor='w')
    fields=[]
    for label in ['Frase secreta','Confirmar frase']:
        ttk.Label(box,text=label).pack(anchor='w')
        entry=ttk.Entry(box,show='●',width=56)
        entry.pack(pady=5)
        fields.append(entry)
    target=tk.StringVar()
    def choose():
        folder=filedialog.askdirectory(parent=win,mustexist=True,title='Pasta privada para recuperação')
        if folder:target.set(folder)
    ttk.Button(box,text='Escolher pasta de recuperação',command=choose).pack(pady=6)
    ttk.Label(box,textvariable=target,wraplength=410).pack()
    def submit():
        phrase=fields[0].get()
        if not target.get() or not 24<=len(phrase.strip())<=200 or phrase!=fields[1].get() or len(phrase.encode())>512:
            messagebox.showwarning('Conferência','Confira a pasta, o tamanho e a confirmação da frase.',parent=win)
            return
        try:
            create(home,Path(target.get()),phrase.encode())
        except Exception:
            messagebox.showerror('Operação interrompida','Verifique a pasta de recuperação e as permissões. Se o PEM já existir, use a mesma frase. Nada será sobrescrito.',parent=win)
            return
        for entry in fields:entry.delete(0,tk.END)
        messagebox.showinfo('Concluído','Ambas as cópias foram verificadas. Guarde a cópia de recuperação e a frase em locais separados.',parent=win)
        win.destroy()
    ttk.Button(box,text='Criar chave e validar recuperação',command=submit).pack(pady=8)
    fields[0].focus_set()
    win.mainloop()


if __name__=='__main__':
    main()
