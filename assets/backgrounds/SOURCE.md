# calm.png

Own work, released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

A vertical gradient from deep lapis (`#050f33`) to deep teal (`#04313a`), generated once with ffmpeg:

```bash
ffmpeg -f lavfi -i "gradients=s=1920x1080:c0=0x050f33:c1=0x04313a:x0=0:y0=0:x1=0:y1=1079:nb_colors=2:d=1:r=1:speed=0.00001" \
  -frames:v 1 -pix_fmt rgb24 calm.png
```
