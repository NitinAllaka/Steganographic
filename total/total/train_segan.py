import sys
sys.path.append('d:/project/major/total')
import torch
import torch.nn as nn
import torch.optim as optim
import matplotlib.pyplot as plt
import numpy as np
import pickle
from tqdm import tqdm
from torch.utils.data import DataLoader, random_split
from training.dataset import SpeechEnhancementDataset
from models.unet import UNet
from evaluation.metrics import evaluate_metrics

print('Imports successful! Starting TQDM-integrated ML pipeline...')

csv_path = './training/train_meta.csv'
try:
    full_dataset = SpeechEnhancementDataset(csv_path)
    total = len(full_dataset)
    print(f'Total Audio Samples loaded: {total}')
    
    tr_size = int(0.8 * total)
    ts_size = int(0.1 * total)
    vl_size = total - tr_size - ts_size
    
    tr_data, ts_data, vl_data = random_split(full_dataset, [tr_size, ts_size, vl_size])
    
    train_loader = DataLoader(tr_data, batch_size=8, shuffle=True)
    val_loader = DataLoader(vl_data, batch_size=8, shuffle=False)
    test_loader = DataLoader(ts_data, batch_size=4, shuffle=False)
    print(f'Training: {tr_size} | Validation: {vl_size} | Test: {ts_size}')

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = UNet(in_channels=1, out_channels=1).to(device)

    epochs = 7
    learning_rate = 1e-3
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)

    tr_losses, vl_losses = [], []
    print('Starting TQDM tracking across training epochs...')

    for epoch in range(epochs):
        model.train()
        running_tr = 0.0
        
        # TQDM wrapper inserted here as requested!
        pbar = tqdm(train_loader, desc=f"Epoch [{epoch+1}/{epochs}]", unit="batch")
        for batch in pbar:
            noisy, clean = batch['noisy_mag'].to(device), batch['clean_mag'].to(device)
            optimizer.zero_grad()
            enhanced_pred, _ = model(noisy)
            loss = criterion(enhanced_pred, clean)
            loss.backward()
            optimizer.step()
            
            c_loss = loss.item()
            running_tr += c_loss * noisy.size(0)
            pbar.set_postfix({"Loss": f"{c_loss:.4f}"})

        model.eval()
        running_vl = 0.0
        with torch.no_grad():
            for batch in val_loader:
                noisy, clean = batch['noisy_mag'].to(device), batch['clean_mag'].to(device)
                enhanced_pred, _ = model(noisy)
                loss = criterion(enhanced_pred, clean)
                running_vl += loss.item() * noisy.size(0)
                
        t_l = running_tr / tr_size
        v_l = running_vl / vl_size
        tr_losses.append(t_l)
        vl_losses.append(v_l)
        print(f'Done Epoch {epoch+1} -> Val_Loss: {v_l:.4f}')

    plt.plot(range(1, epochs+1), tr_losses, label='Train MSE')
    plt.plot(range(1, epochs+1), vl_losses, label='Valid MSE')
    plt.xlabel('Epochs')
    plt.ylabel('Loss Value')
    plt.legend()
    plt.show()

    print('Calculating SNR averages on test pool...')
    model.eval()
    snr_track = []
    with torch.no_grad():
       for batch in test_loader:
           noisy, clean = batch['noisy_mag'].to(device), batch['clean_mag'].to(device)
           enhanced, _ = model(noisy)
           for i in range(clean.size(0)):
               try:
                 snr_res = evaluate_metrics(clean[i].cpu().numpy(), enhanced[i].cpu().numpy())
                 snr_track.append(snr_res.get('snr', 0))
               except:
                   pass
    if snr_track:
        print(f'Average Validation Testing SNR Value: {np.mean(snr_track):.2f}')
    else:
        print('SNR could not be computed on the test set.')

    target = 'trained_segan_model.pkl'
    with open(target, 'wb') as f:
        pickle.dump(model.state_dict(), f)
    print(f'Completed model savings inside: {target}')

except FileNotFoundError:
    print("Cannot find 'train_meta.csv'. Make sure preprocessing is complete and path is valid.")
