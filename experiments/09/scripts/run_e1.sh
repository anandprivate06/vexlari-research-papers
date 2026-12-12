#!/bin/bash
# runs E1 in three groups (each under the 300 s limit) from experiments/09/scratch
cd /home/azureuser/research-papers/experiments/09/scratch
E="env -i HOME=$HOME PATH=/usr/bin:/bin timeout 300 ../venv/bin/python -I ../scripts/e1_primitives.py sc.json"
$E ../raw/e1_primitives_g1.json "ECDSA-P256-SHA256|RSA-3072-PSS-SHA256|Ed25519|ML-DSA-44|ML-DSA-65|ML-DSA-87|Falcon-512" > ../raw/e1_stdout_g1.txt 2>&1; echo "rc=$?" >> ../raw/e1_stdout_g1.txt
$E ../raw/e1_primitives_g2.json "SPHINCS+-SHA2-128s-simple|SPHINCS+-SHA2-128f-simple" > ../raw/e1_stdout_g2.txt 2>&1; echo "rc=$?" >> ../raw/e1_stdout_g2.txt
$E ../raw/e1_primitives_g3.json "SPHINCS+-SHA2-192s-simple|SPHINCS+-SHA2-256f-simple" > ../raw/e1_stdout_g3.txt 2>&1; echo "rc=$?" >> ../raw/e1_stdout_g3.txt
