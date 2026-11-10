# Sandbox image: Python plus the libraries the Sensei curriculum uses.
# WITH_TORCH=0 builds a much smaller image without PyTorch.
FROM python:3.12-slim
ARG WITH_TORCH=1
RUN pip install --no-cache-dir "numpy>=2,<3" "scikit-learn>=1.5,<2" "sympy>=1.13,<2" \
 && if [ "$WITH_TORCH" = "1" ]; then pip install --no-cache-dir "torch>=2.5,<3" --index-url https://download.pytorch.org/whl/cpu; fi
COPY runner.py /runner.py
USER 65534:65534
EXPOSE 8100
CMD ["python", "/runner.py"]
