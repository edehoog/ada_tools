# Video stitcher

## Installation
For stitching together videos in order, order is based on filenames.
Intended for use with our OBS recordings.

To install:
```
pip install --force-reinstall "git+https://gitlab.com/ada-chem/ada_tools.git@4-video-stitching#egg=ada_tools.video_stitcher&subdirectory=packages/video_stitcher"
```

This package also relies on `ffmpeg`. To install `ffmpeg`:

On Linux:
1. `sudo apt install ffmpeg`

On Windows:
1. Download [a compiled version of ffmpeg](https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-full.7z).
2. Extract the folder somewhere (tester placed folder into `C:\Program Files`).
3. Rename the folder to `ffmpeg`.
    * At this point, the folder structure should look something like this:
   ```
    your-chosen-location
    │   ffmpeg
    |   |   bin
    |   |   | ...
    |   |   doc
    |   |   | ...
    |   |   presets
    |   |   | ...
    |   |   LICENSE
    |   |   README.txt
    ```
4. Press the Windows key and search for "Edit the system environment variables".
5. Click the "Environment Variables" button on the bottom right of the window.
6. Add ```your-chosen-location\ffmpeg\bin``` to either your user path or the system path.
7. Verify that `ffmpeg` is installed by opening Powershell and doing 
   ```
   ffmpeg -version
   ```