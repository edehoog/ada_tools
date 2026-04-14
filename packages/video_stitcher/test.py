from ada_tools.video_stitcher.video_stitcher import VideoStitcher
import os

print(os.getcwd())

vs = VideoStitcher(os.path.join("ada_tools", "test_videos"), "output.mkv")
vs.stitch(watermark=True)
