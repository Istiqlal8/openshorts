"""Where text burned into a 9:16 clip stays clear of TikTok's own interface.

Fractions of the frame, measured on a TikTok screenshot (30-dec-2026): the
like/comment/share column takes the right 14% from mid-frame down, and the
product basket, the username and the caption sit at the bottom.
"""
SIDE = 0.14      # kept on both sides, so centred text stays centred
BOTTOM = 0.23
WIDTH = 1 - 2 * SIDE
