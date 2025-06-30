conda deactivate
conda remove -n qiskit-cert --all
conda create -n qiskit-cert python=3.10 -y
conda activate qiskit-cert
pip install qiskit-terra==0.25.0
pip install qiskit-aer==0.12.2
pip install qiskit-ibmq-provider==0.20.2

