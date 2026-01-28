from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="django-pagopar",
    version="1.0.0",
    author="Fabrizio Coscia",
    author_email="fabricoscia@gmail.com",
    description="Integración de PagoPar para Django - Pagos recurrentes y catastro de tarjetas",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/fscoscia/django-pagopar",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Framework :: Django",
        "Framework :: Django :: 3.2",
        "Framework :: Django :: 4.0",
        "Framework :: Django :: 4.1",
        "Framework :: Django :: 4.2",
        "Framework :: Django :: 5.0",
    ],
    python_requires=">=3.8",
    install_requires=[
        "Django>=3.2",
        "requests>=2.28.0",
        "djangorestframework>=3.14.0",
    ],
    include_package_data=True,
    zip_safe=False,
)
