"""Export fixtures validate codecs/format handling, never model inference."""
from pathlib import Path
from PIL import Image
import pytest
from backend.media_exports import validate_frames,export_image,export_gif,build_video_command,read_progress

def frames(tmp_path):
    folder=tmp_path/'frames';folder.mkdir()
    for i,color in enumerate(['red','green','blue']):
        Image.new('RGB',(32,32),color).save(folder/f'frame_{i:06d}.png')
    return folder

def test_frame_sequence_is_contiguous_and_geometry_is_checked(tmp_path):
    folder=frames(tmp_path)
    assert len(validate_frames(folder,3,32,32))==3
    (folder/'frame_000001.png').unlink()
    with pytest.raises(ValueError,match='quadros'):validate_frames(folder,3,32,32)

def test_complete_one_based_frames_are_accepted_for_export(tmp_path):
    folder=frames(tmp_path)
    for i in reversed(range(3)):
        (folder/f'frame_{i:06d}.png').rename(folder/f'frame_{i+1:06d}.png')
    sequence=validate_frames(folder,3,32,32)
    assert [p.name for p in sequence]==['frame_000001.png','frame_000002.png','frame_000003.png']
    command=build_video_command('ffmpeg','frame_%06d.png',tmp_path/'result.mp4',
                                fps=8,frames=3,encoder='libaom-av1',start_number=1)
    assert command[command.index('-start_number')+1]=='1'
    (folder/'frame_000002.png').rename(folder/'frame_000004.png')
    with pytest.raises(ValueError,match='lacunas'):
        validate_frames(folder,3,32,32)


def test_wrong_geometry_and_corrupt_frames_are_rejected(tmp_path):
    folder=frames(tmp_path)
    with pytest.raises(ValueError,match='dimens'):validate_frames(folder,3,64,32)
    (folder/'frame_000000.png').write_bytes(b'not an image')
    with pytest.raises(ValueError):validate_frames(folder,3,32,32)

def test_real_gif_export_preserves_frames_and_sources(tmp_path):
    folder=frames(tmp_path);output=tmp_path/'result.gif'
    result=export_gif(validate_frames(folder,3,32,32),output,8)
    with Image.open(output) as image:assert image.n_frames==3
    assert result['frames']==3 and result['requested_fps']==8
    assert result['actual_duration_seconds']>0 and len(list(folder.glob('*.png')))==3

def test_jpg_and_png_are_actual_decodable_images(tmp_path):
    folder=frames(tmp_path);source=folder/'frame_000000.png'
    for fmt in ['png','jpg']:
        out=tmp_path/('result.'+fmt);export_image(source,out,fmt)
        with Image.open(out) as image:assert image.size==(32,32)

def test_export_arguments_do_not_change_generated_frame_count(tmp_path):
    command=build_video_command('ffmpeg',tmp_path/'frame_%06d.png',tmp_path/'video.mp4',fps=8,frames=9,encoder='libaom-av1')
    assert command[command.index('-framerate')+1]=='8'
    assert command[command.index('-frames:v')+1]=='9'
    assert '-r' not in command and 'minterpolate' not in command
    assert command[command.index('-fps_mode')+1]=='passthrough'

def test_unknown_encoder_and_format_are_not_interpolated(tmp_path):
    with pytest.raises(ValueError):
        build_video_command('ffmpeg',tmp_path/'x',tmp_path/'x.mp4',fps=8,frames=9,encoder='libaom-av1;rm -rf')
    with pytest.raises(ValueError):export_image(frames(tmp_path)/'frame_000000.png',tmp_path/'x','exe')

def test_progress_requires_actual_native_events():
    assert read_progress('noise without progress',20) is None
    assert read_progress('  |====== 3/20 - 1.4s/it',20)=={'completed_steps':3,'total_steps':20}
    assert read_progress(' 21/20',20) is None
