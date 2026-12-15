from setuptools import setup

PRC_DATA = """
load-display pandagles2
aux-display pandagles
notify-level info
framebuffer-srgb true
"""

setup(
    name="CSMobile",
    version="0.6.0",
    options={
        "build_apps": {
            "requirements_path": "android-requirements.txt",
            "application_id": "com.dan1ilcode.csmobile",
            "android_version_code": 6,
            "platforms": ["android"],
            "android_abis": ["arm64-v8a"],
            "android_min_sdk_version": 23,
            "android_target_sdk_version": 35,
            "gui_apps": {
                "csmobile": "main.py",
            },
            "log_filename": "$USER_APPDATA/CSMobile/output.log",
            "log_append": False,
            "plugins": [
                "pandagles2",
                "pandagles",
                "p3openal_audio",
                "p3ffmpeg",
            ],
            "include_patterns": [
                "logo.png",
                "intro.mp4",
                "engine/dtge/*.py",
                "engine/gameplay.py",
                "engine/session.py",
                "models/*.py",
                "models/*.egg",
                "models/**/*.egg",
                "models/**/*.bam",
                "models/**/*.png",
                "models/**/*.jpg",
            ],
            "extra_prc_data": PRC_DATA,
        },
    },
    classifiers=["Topic :: Games/Entertainment"],
)
