import json

cells_content = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# SEGAN Training Workflow\n",
            "This notebook builds the preprocessing splitting steps, declares a Generator Unet configuration, and runs an internal loop executing model checkpoints natively."
        ]
    },
    {
        "cell_type": "code",
        "metadata": {},
        "id": "code_import",
        "outputs": [],
        "execution_count": None,
        "source": [
            "import torch\n",
            "import torch.nn as nn\n",
            "import torch.optim as optim\n",
            "import matplotlib.pyplot as plt\n",
            "from torch.utils.data import DataLoader, random_split\n",
            "import numpy as np\n",
            "import sys\n",
            "sys.path.append('d:/project/major/total')\n",
            "from training.dataset import SpeechEnhancementDataset\n",
            "from models.unet import UNet\n",
            "from evaluation.metrics import evaluate_metrics\n",
            "print('Imports successful!')\n"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Load and Split the Dataset\n",
            "Allocating our sets cleanly: **80% train, 10% valid, 10% test** sizes tracking audio matrices properly."
        ]
    },
     {
        "cell_type": "code",
        "metadata": {},
        "id": "code_split",
        "outputs": [],
        "execution_count": None,
        "source": [
            "csv_path = './training/train_meta.csv'\n",
            "full_dataset = SpeechEnhancementDataset(csv_path)\n",
            "total = len(full_dataset)\n",
            "print(f'Total Audio Samples loaded: {total}')\n",
            "\n",
            "tr_size = int(0.8 * total)\n",
            "ts_size = int(0.1 * total)\n",
            "vl_size = total - tr_size - ts_size\n",
            "\n",
            "tr_data, ts_data, vl_data = random_split(full_dataset, [tr_size, ts_size, vl_size])\n",
            "\n",
            "train_loader = DataLoader(tr_data, batch_size=8, shuffle=True)\n",
            "val_loader = DataLoader(vl_data, batch_size=8, shuffle=False)\n",
            "test_loader = DataLoader(ts_data, batch_size=4, shuffle=False)\n",
            "print(f'Training: {tr_size} | Validation: {vl_size} | Test: {ts_size}')\n"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Define Hyperparameters & U-Net (Generator)\n",
            "Initialize Mean Squared Error tracking and Adam optimizer sequence."
        ]
    },
    {
        "cell_type": "code",
        "metadata": {},
        "id": "code_model",
        "outputs": [],
        "execution_count": None,
        "source": [
            "device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')\n",
            "model = UNet(in_channels=1, out_channels=1).to(device)\n",
            "\n",
            "epochs = 7\n",
            "learning_rate = 1e-3\n",
            "\n",
            "criterion = nn.MSELoss()\n",
            "optimizer = optim.Adam(model.parameters(), lr=learning_rate)\n",
            "print('Model Initialization Done.')\n"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": ["### The Training Loop Protocol\nExecuting forward backward loss steps calculating differences across 7 iterations."]
    },
    {
        "cell_type": "code",
        "metadata": {},
        "id": "code_train",
        "outputs": [],
        "execution_count": None,
        "source": [
            "tr_losses, vl_losses = [], []\n",
            "\n",
            "for epoch in range(epochs):\n",
            "    model.train()\n",
            "    running_tr = 0.0\n",
            "    for batch in train_loader:\n",
            "        noisy, clean = batch['noisy_mag'].to(device), batch['clean_mag'].to(device)\n",
            "        \n",
            "        optimizer.zero_grad()\n",
            "        enhanced_pred, mask = model(noisy)\n",
            "        \n",
            "        loss = criterion(enhanced_pred, clean)\n",
            "        loss.backward()\n",
            "        optimizer.step()\n",
            "        \n",
            "        running_tr += loss.item() * noisy.size(0)\n",
            "\n",
            "    model.eval()\n",
            "    running_vl = 0.0\n",
            "    with torch.no_grad():\n",
            "        for batch in val_loader:\n",
            "            noisy, clean = batch['noisy_mag'].to(device), batch['clean_mag'].to(device)\n",
            "            enhanced_pred, _ = model(noisy)\n",
            "            loss = criterion(enhanced_pred, clean)\n",
            "            running_vl += loss.item() * noisy.size(0)\n",
            "            \n",
            "    t_l = running_tr / tr_size\n",
            "    v_l = running_vl / vl_size\n",
            "    tr_losses.append(t_l)\n",
            "    vl_losses.append(v_l)\n",
            "    print(f'Epoch {epoch+1}/{epochs} | Tr_Loss: {t_l:.4f} | Val_Loss: {v_l:.4f}')\n"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Standard Audio Evaluation\n",
            "Classification Accuracy vs Precision aren't used for Signal generation processing. We test SNR instead alongside Loss convergence visualizations."
        ]
    },
     {
        "cell_type": "code",
        "metadata": {},
        "id": "code_eval",
        "outputs": [],
        "execution_count": None,
        "source": [
            "# Evaluate signal tracking metrics dynamically\n",
            "plt.plot(range(1, epochs+1), tr_losses, label='Train MSE')\n",
            "plt.plot(range(1, epochs+1), vl_losses, label='Valid MSE')\n",
            "plt.xlabel('Epochs')\n",
            "plt.ylabel('Loss Value')\n",
            "plt.legend()\n",
            "plt.show()\n",
            "\n",
            "print('Calculating SNR averages on test pool...\\n')\n",
            "model.eval()\n",
            "snr_track = []\n",
            "with torch.no_grad():\n",
            "   for batch in test_loader:\n",
            "       noisy, clean = batch['noisy_mag'].to(device), batch['clean_mag'].to(device)\n",
            "       enhanced, _ = model(noisy)\n",
            "       for i in range(clean.size(0)):\n",
            "           try:\n",
            "             snr_res = evaluate_metrics(clean[i].cpu().numpy(), enhanced[i].cpu().numpy())\n",
            "             snr_track.append(snr_res.get('snr', 0))\n",
            "           except:\n",
            "               pass\n",
            "print(f'Average Validation Testing SNR Value: {np.mean(snr_track):.2f}')\n"
        ]
    },
     {
        "cell_type": "markdown",
        "metadata": {},
        "source": ["### Final Output File Checkpoint\nSaving weights strictly natively using pickle `.pkl` formatting as strictly requested."]
    },
     {
        "cell_type": "code",
        "metadata": {},
        "id": "code_saving",
        "outputs": [],
        "execution_count": None,
        "source": [
            "import pickle\n",
            "target = 'trained_segan_model.pkl'\n",
            "with open(target, 'wb') as f:\n",
            "    pickle.dump(model.state_dict(), f)\n",
            "print(f'Completed model savings inside: {target}')\n"
        ]
    }
]

notebook = {
    "cells": cells_content,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

with open("d:/project/major/total/train_segan.ipynb", "w") as f:
    json.dump(notebook, f, indent=2)

print("Notebook generated successfully!")
