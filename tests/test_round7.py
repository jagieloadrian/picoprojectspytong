import stubs
from modules.gifplayer import AnimationPlayer, FRAME_SIZE


class Display:
    def blit_buffer(self, buffer, x, y, w, h):
        self.frame = bytes(buffer)


def should_start_at_pixel_data_when_header_has_color_masks():
    display = Display()
    player = AnimationPlayer(display, anim_root='anim', switch_time=0)
    player._play(player.animations[0])
    with open(player.animations[0][0], 'rb') as f:
        data = f.read()
    assert display.frame == data[66:66 + FRAME_SIZE]


should_start_at_pixel_data_when_header_has_color_masks()
print('ok should_start_at_pixel_data_when_header_has_color_masks')
