# Step 1: Install Conda (Miniforge recommended for M1/M2/M3 Macs)
# Step 2: Create the environment
conda create -n qiskit-cert python=3.10 -y
conda activate qiskit-cert

# Step 3: Install all required packages
pip install -r requirements.txt

# Step 4: Register the Jupyter kernel (optional)
python -m ipykernel install --user --name qiskit-cert --display-name "Python 3.10 (Qiskit-Cert)"

