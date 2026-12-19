"""Per-generation Windows Job Object, established before running native code."""
import os
import subprocess

class WindowsOwnedJob:
    def __init__(self):
        import ctypes as c
        from ctypes import wintypes as w
        self.c,self.w=c,w
        self.kernel=c.WinDLL('kernel32',use_last_error=True)
        k=self.kernel
        class Limits(c.Structure):
            _fields_=[('process_time',c.c_longlong),('job_time',c.c_longlong),('flags',w.DWORD),
                      ('min_working_set',c.c_size_t),('max_working_set',c.c_size_t),
                      ('active_limit',w.DWORD),('affinity',c.c_size_t),('priority',w.DWORD),('scheduling',w.DWORD)]
        class Io(c.Structure):
            _fields_=[(name,c.c_ulonglong) for name in ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')]
        class Extended(c.Structure):
            _fields_=[('basic',Limits),('io',Io),('process_memory',c.c_size_t),
                      ('job_memory',c.c_size_t),('peak_process',c.c_size_t),('peak_job',c.c_size_t)]
        class ThreadEntry(c.Structure):
            _fields_=[('dwSize',w.DWORD),('cntUsage',w.DWORD),('th32ThreadID',w.DWORD),
                      ('th32OwnerProcessID',w.DWORD),('tpBasePri',w.LONG),('tpDeltaPri',w.LONG),('dwFlags',w.DWORD)]
        self.ThreadEntry=ThreadEntry
        for name,args,ret in [
            ('CreateJobObjectW',[c.c_void_p,w.LPCWSTR],w.HANDLE),
            ('SetInformationJobObject',[w.HANDLE,c.c_int,c.c_void_p,w.DWORD],w.BOOL),
            ('AssignProcessToJobObject',[w.HANDLE,w.HANDLE],w.BOOL),
            ('OpenProcess',[w.DWORD,w.BOOL,w.DWORD],w.HANDLE),
            ('TerminateJobObject',[w.HANDLE,w.UINT],w.BOOL),
            ('CloseHandle',[w.HANDLE],w.BOOL),
            ('CreateToolhelp32Snapshot',[w.DWORD,w.DWORD],w.HANDLE),
            ('Thread32First',[w.HANDLE,c.POINTER(ThreadEntry)],w.BOOL),
            ('Thread32Next',[w.HANDLE,c.POINTER(ThreadEntry)],w.BOOL),
            ('OpenThread',[w.DWORD,w.BOOL,w.DWORD],w.HANDLE),
            ('ResumeThread',[w.HANDLE],w.DWORD),
        ]:
            function=getattr(k,name);function.argtypes=args;function.restype=ret
        self.handle=k.CreateJobObjectW(None,None)
        if not self.handle:raise OSError('Falha ao criar a proteção do motor multimídia')
        limits=Extended();limits.basic.flags=0x2000
        if not k.SetInformationJobObject(self.handle,9,c.byref(limits),c.sizeof(limits)):
            self.close();raise OSError('Falha ao configurar a proteção do motor multimídia')

    def attach_and_resume(self, process):
        c,k=self.c,self.kernel
        handle=k.OpenProcess(0x0100|0x0001,False,process.pid)  # SET_QUOTA | TERMINATE
        if not handle:raise OSError('Não foi possível proteger o processo multimídia')
        try:
            if not k.AssignProcessToJobObject(self.handle,handle):
                raise OSError('Não foi possível associar o processo ao Job Object')
        finally:k.CloseHandle(handle)
        snapshot=k.CreateToolhelp32Snapshot(0x00000004,0)  # TH32CS_SNAPTHREAD
        if snapshot in (None,c.c_void_p(-1).value):raise OSError('Não foi possível localizar a thread do motor')
        try:
            entry=self.ThreadEntry();entry.dwSize=c.sizeof(entry)
            ok=k.Thread32First(snapshot,c.byref(entry))
            while ok:
                if entry.th32OwnerProcessID==process.pid:
                    thread=k.OpenThread(0x0002,False,entry.th32ThreadID)
                    if not thread:raise OSError('Não foi possível abrir a thread do motor')
                    try:
                        if k.ResumeThread(thread)==0xFFFFFFFF:raise OSError('Não foi possível iniciar a thread protegida')
                    finally:k.CloseHandle(thread)
                    return
                entry.dwSize=c.sizeof(entry)
                ok=k.Thread32Next(snapshot,c.byref(entry))
            raise OSError('Thread do motor não encontrada')
        finally:k.CloseHandle(snapshot)

    def terminate(self):
        if self.handle:self.kernel.TerminateJobObject(self.handle,1)

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle);self.handle=None

def start_owned(argv, **kwargs):
    if os.name!='nt':return subprocess.Popen(argv,**kwargs),None
    job=WindowsOwnedJob();process=None
    try:
        # CREATE_SUSPENDED prevents children escaping before assignment.
        kwargs['creationflags']=kwargs.get('creationflags',0)|0x00000004
        process=subprocess.Popen(argv,**kwargs)
        job.attach_and_resume(process)
        return process,job
    except BaseException:
        job.close()
        if process is not None:
            try:process.kill();process.wait(timeout=5)
            finally:
                if process.stdout:process.stdout.close()
        raise
