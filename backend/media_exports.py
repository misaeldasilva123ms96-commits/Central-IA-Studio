"""Local exports with validated frames and explicit native codec capabilities."""
import json,re,shutil,time
from contextlib import contextmanager
from tempfile import NamedTemporaryFile
from pathlib import Path
from PIL import Image,UnidentifiedImageError
from .media_native import run_owned

ENCODERS={'libaom-av1': ['-cpu-used','8','-crf','36','-threads','2'],
          'libsvtav1': ['-preset','12','-crf','36','-threads','2'],
          'h264_mf': ['-b:v','2M'],
          'libopenh264': ['-b:v','2M'],
          'libvpx-vp9': ['-deadline','realtime','-cpu-used','8','-crf','34','-b:v','0','-threads','2']}

def validate_frames(folder,count,width,height):
    paths=sorted(Path(folder).glob('frame_*.png'))
    # Accept a complete sequence starting at zero or one. Reject gaps and extra frames.
    if not paths or len(paths)!=count or not any(
        all(path.name==f'frame_{i:06d}.png' and path.is_file()
            for i,path in enumerate(paths,start)) for start in (0,1)
    ):
        raise ValueError(f'O motor salvou {len(paths)} de {count} quadros esperados ou deixou lacunas na sequência. Consulte o registro em Detalhes.')
    for path in paths:
        try:
            with Image.open(path) as image:
                if image.size!=(width,height):raise ValueError('As dimensões dos quadros diferem da solicitação')
                image.verify()
        except (OSError,UnidentifiedImageError) as error:raise ValueError('Quadro PNG inválido: '+path.name) from error
    return paths

@contextmanager
def temporary_output(target):
    with NamedTemporaryFile(dir=target.parent, prefix='.studio-', suffix='.partial'+target.suffix, delete=False) as file:
        path=Path(file.name)
    try:
        yield path
    finally:
        path.unlink(missing_ok=True)


def export_image(source,target,fmt):
    if fmt not in ('png','jpg'):raise ValueError('Formato de imagem não suportado')
    target=Path(target);target.parent.mkdir(parents=True,exist_ok=True)
    with temporary_output(target) as temporary:
        with Image.open(source) as image:
            image.convert('RGB').save(temporary,format='PNG' if fmt=='png' else 'JPEG',**({'quality':95} if fmt=='jpg' else {}))
        temporary.replace(target)
    return dict(path=str(target),format=fmt)

def export_gif(frames,target,fps,cancelled=lambda:False):
    if not frames or not 1<=fps<=120:raise ValueError('Quadros ou FPS inválidos')
    # GIF timing uses 10 ms units; report actual playback duration separately.
    duration=max(10,round(100/fps)*10)
    images=[]
    try:
        for path in frames:
            if cancelled():raise ValueError('Exportação cancelada; quadros preservados')
            with Image.open(path) as image:images.append(image.convert('RGB'))
        target=Path(target)
        with temporary_output(target) as temporary:
            images[0].save(temporary,format='GIF',save_all=True,append_images=images[1:],duration=duration,loop=0,optimize=False)
            if cancelled():raise ValueError('Exportação cancelada; quadros preservados')
            temporary.replace(target)
        with Image.open(target) as result:
            actual_frames=result.n_frames
            actual_duration=0
            for i in range(actual_frames):result.seek(i);actual_duration+=result.info.get('duration',duration)
        return dict(path=str(target),format='gif',frames=actual_frames,requested_fps=fps,
                    actual_duration_seconds=actual_duration/1000,generated_frames=len(frames))
    finally:
        for image in images:image.close()

def build_video_command(executable,pattern,target,*,fps,frames,encoder,start_number=0):
    if encoder not in ENCODERS:raise ValueError('Encoder não suportado ou não verificado')
    if type(fps)is not int or not 1<=fps<=120 or type(frames)is not int or not 1<=frames<=4097:
        raise ValueError('FPS ou quadros inválidos')
    target=Path(target)
    if target.suffix not in ('.mp4','.webm'):raise ValueError('Formato de vídeo não suportado')
    if target.suffix=='.webm' and encoder!='libvpx-vp9':raise ValueError('WebM exige encoder VP9')
    if target.suffix=='.mp4' and encoder=='libvpx-vp9':raise ValueError('Selecione um encoder MP4 verificado')
    return [str(executable),'-y','-hide_banner','-loglevel','error','-framerate',str(fps),'-start_number',str(start_number),
            '-i',str(pattern),'-frames:v',str(frames),'-an','-c:v',encoder,*ENCODERS[encoder],
            '-pix_fmt','yuv420p','-fps_mode','passthrough',
            *(['-movflags','+faststart'] if target.suffix=='.mp4' else []),str(target)]

def read_progress(line,total_steps):
    match=re.search(r'(?<![0-9])(\d+)\s*/\s*(\d+)(?![0-9])',line)
    if not match:return None
    done,total=map(int,match.groups())
    if total!=total_steps or not 0<=done<=total or total<=0:return None
    return dict(completed_steps=done,total_steps=total)

def native_text(executable,args,timeout=30):
    lines=[]
    result=run_owned([str(executable),*args],Path(executable).resolve().parent,lines.append,timeout=timeout)
    if result['returncode']!=0 or result.get('timed_out'):raise ValueError('FFmpeg indisponível: '+'\n'.join(lines)[-2000:])
    return '\n'.join(lines)

def probe_ffmpeg(executable):
    encoders=native_text(executable,['-hide_banner','-encoders'])
    available=[name for name in ENCODERS if re.search(r'\b'+re.escape(name)+r'\b',encoders)]
    return dict(executable=str(Path(executable).resolve()),encoders=available,
                version=native_text(executable,['-version']),license=native_text(executable,['-L']),
                inference_validated=False)

def choose_encoder(executable,folder,capabilities,cancelled=lambda:False):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    fixture=folder/'codec-diagnostic.png';Image.new('RGB',(128,128),(30,70,150)).save(fixture)
    errors={}
    try:
        for encoder in ('libaom-av1','libsvtav1','h264_mf','libopenh264'):
            if encoder not in capabilities['encoders']:continue
            if cancelled():raise ValueError('Diagnóstico cancelado')
            output=folder/('codec-'+encoder+'.mp4')
            command=[str(executable),'-y','-hide_banner','-loglevel','error','-loop','1','-framerate','8','-i',str(fixture),
                     '-frames:v','2','-an','-c:v',encoder,*ENCODERS[encoder],'-pix_fmt','yuv420p',str(output)]
            lines=[]
            result=run_owned(command,folder,lines.append,cancelled=cancelled,timeout=120)
            output.unlink(missing_ok=True)
            if result['returncode']==0 and not result.get('timed_out') and not result.get('cancelled'):return encoder
            errors[encoder]='\n'.join(lines)[-1000:]
        raise ValueError('Nenhum encoder MP4 passou no teste real: '+json.dumps(errors,ensure_ascii=False))
    finally:fixture.unlink(missing_ok=True)

def export_video(executable,ffprobe,folder,target,parameters,encoder,on_line,cancelled=lambda:False):
    folder=Path(folder);target=Path(target)
    frames=validate_frames(folder,parameters.frames,parameters.width,parameters.height)
    started=time.monotonic()
    # Keep suffix so FFmpeg selects the intended muxer; originals remain intact.
    with temporary_output(target) as temporary:
        command=build_video_command(executable,'frame_%06d.png',temporary,
                                    fps=parameters.fps,frames=parameters.frames,encoder=encoder,
                                    start_number=int(frames[0].stem.removeprefix('frame_')))
        result=run_owned(command,folder,on_line,cancelled=cancelled)
        if result.get('cancelled') or cancelled():
            raise ValueError('Exportação cancelada; quadros preservados')
        if result['returncode']!=0:raise ValueError('Falha na conversão; quadros originais preservados')
        probe=json.loads(native_text(ffprobe,['-v','error','-count_frames','-show_streams','-show_format','-of','json',str(temporary)],timeout=120))
        stream=next((s for s in probe.get('streams',[]) if s.get('codec_type')=='video'),None)
        if not stream or int(stream.get('nb_read_frames',0))!=len(frames) or (stream['width'],stream['height'])!=(parameters.width,parameters.height):
            raise ValueError('A exportação alterou a quantidade de quadros ou dimensões; originais preservados')
        if cancelled():raise ValueError('Exportação cancelada; quadros preservados')
        temporary.replace(target)
    return dict(path=str(target),encoder=encoder,probe=probe,elapsed=time.monotonic()-started,
                frames=len(frames),fps=parameters.fps)
