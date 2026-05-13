from setuptools import setup, find_packages

setup(
    name="pdf-redact",
    version="1.0.0",
    packages=find_packages(),
    py_modules=['main'],
    install_requires=[
        "pymupdf",
        "pytesseract",
        "Pillow",
    ],
    entry_points={
        "console_scripts": [
            "pdf-redact=main:main",
        ],
    },
)
