"""Capture the stock library's synchronous callback in a fresh process, with no playback."""
import ctypes as c
from pathlib import Path
import sys

if __name__=="__main__":
    folder = Path(sys.argv[1]).resolve(strict=True)
    lib = c.CDLL(str(folder/"libespeak-ng.dll"))
    lib.espeak_Initialize.argtypes = (c.c_int,c.c_int,c.c_char_p,c.c_int)
    if lib.espeak_Initialize(2,0,str(folder).encode(),0)!=22050:
        raise RuntimeError("native rate")
    frames = []
    @c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_int,c.c_void_p)
    def accept(data,n,events):
        if data and n:
            frames.append(c.string_at(data,2*n))
        return 0
    lib.espeak_SetSynthCallback(accept)
    if lib.espeak_SetVoiceByName(b"en-us"):
        raise RuntimeError("voice")
    for k,n in [(1,175),(3,50),(2,80),(7,0)]:
        if lib.espeak_SetParameter(k,n,0):
            raise RuntimeError("settings")
    text = sys.argv[2].encode("ascii")
    lib.espeak_Synth.argtypes = (c.c_char_p,c.c_size_t,c.c_uint,c.c_int,c.c_uint,c.c_uint,c.c_void_p,c.c_void_p)
    if lib.espeak_Synth(text,len(text)+1,0,1,0,0x1001,None,None):
        raise RuntimeError("synth")
    sys.stdout.buffer.write(b"".join(frames))
