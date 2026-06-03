from setuptools import setup, find_packages

setup(
    name="voicecompanion",
    version="0.1.0",
    description="轻量级AI语音交互伴侣引擎",
    author="VoiceCompanion Team",
    python_requires=">=3.8",
    packages=find_packages(),
    package_data={
        "voicecompanion.web": ["templates/*.html"],
    },
    entry_points={
        "console_scripts": [
            "voicecompanion=voicecompanion.__main__:main",
        ],
    },
    install_requires=[],
    extras_require={
        "full": ["requests>=2.28.0", "pyaudio>=0.2.13"],
    },
)
