import logging
import os
import subprocess
import sys
logger = logging.getLogger(__name__)

class VideoStitcher:
    def __init__(self, path, output_file_name):
        self.path = os.path.join(path)
        self.output_file_name = output_file_name
        self.sorted_video_files = []
        self.watermarked_file_names = []
        logger.info(self.path)
        logger.info(self.output_file_name)

    def find_all_files(self):
        """
        Sets performs a walk of self.path, finding all files in the directory
        and all its subdirectories.
        Then sets self.sorted_video_files according to the filenames.
        """
        name_path_pairs = {}
        for path, subdirs, files in os.walk(self.path):
            for name in files:
                if os.path.getsize(os.path.join(path, name)) > 0:
                    if os.path.join(path, name) != os.path.join(self.path, self.output_file_name):
                        name_path_pairs[name] = os.path.join(path, name)
                else:
                    logger.info(f"{os.path.join(path, name)} has size 0 and is likely corrupted. Will be ignored in stitching.")
        names = list(name_path_pairs.keys())
        names.sort()
        logger.info(names)
        self.sorted_video_files = [name_path_pairs[n] for n in names]
        logger.info(self.sorted_video_files)

    def create_watermarked_videos(self):
        """
        Adds text watermark to videos.
        """
        for file in self.sorted_video_files:
            if file.endswith("mkv") or file.endswith("mp4"):
                if "marked" not in file:
                    text = file
                    if sys.platform.startswith("win"):
                        logger.info(text)
                        text = text.replace("\\", "/")
                        text = text.replace(":", "\:")
                        logger.info(text)

                    watermarked_name = file.replace(".mkv", "marked.mkv")
                    self.watermarked_file_names.append(watermarked_name)
                    command = f"ffmpeg -y -i \"{file}\" \
                                -map 0 -vf \"drawtext=fontsize=20: \
                                fontcolor=red: \
                                font=Sans:text='{text}':x=(w-text_w)/2:y=h-th-10\" \
                                -c copy -c:v libx264 \
                                \"{watermarked_name}\""
                    process = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE)
                    process.wait()

    def prepare_command(self):
        self.command_components = ["ffmpeg"]
        # NO QUESTIONS ASKED
        self.command_components.append("-y")
        # Set all files as inputs
        if self.watermarked_file_names:
            video_files = self.watermarked_file_names
        else:
            video_files = self.sorted_video_files

        for file in video_files:
            self.command_components.append("-i")
            self.command_components.append(f"\"{file}\"")
        # create the filter complex for reencoding
        self.command_components.append("-filter_complex \"")
        # Use the [a] fields if you want to add audio as well.
        for i in range(len(video_files)):
            # self.command_components.append(f"[{i}:v] [{i}:a]")
            self.command_components.append(f"[{i}:v]")
        # self.command_components.append(f"concat=n={len(self.sorted_video_files)}:v=1:a=1 [v] [a] \"")
        # self.command_components.append("-map \"[v]\" -map \"[a]\"")
        self.command_components.append(f"concat=n={len(video_files)}:v=1 [v] \"")
        self.command_components.append("-map \"[v]\" ")
        self.command_components.append(f"{os.path.join(self.path, self.output_file_name)}")
        logger.info(self.command_components)
        logger.info(" ".join(self.command_components))
        self.command = " ".join(self.command_components)

    def run_command(self):
        process = subprocess.Popen(self.command, shell=True, stdout=subprocess.PIPE)
        process.wait()

    def stitch(self, watermark=True):
        self.find_all_files()
        logger.info(self.sorted_video_files)
        if watermark:
            self.create_watermarked_videos()
        self.prepare_command()
        self.run_command()


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    vs = VideoStitcher("C:\\Users\\User\PycharmProjects\\ada_tools\packages\\video_stitcher\\ada_tools", "output.mkv")
    vs.find_all_files()
    vs.create_watermarked_videos()
    logging.info(vs.watermarked_file_names)
    vs.prepare_command()
    vs.run_command()
