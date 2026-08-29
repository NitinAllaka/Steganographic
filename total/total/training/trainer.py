import os
import torch
import torch.nn as nn
import torch.optim as optim
from tqdm import tqdm
from .dataset import SpeechEnhancementDataset
from ..models.unet import UNet

class SpeechEnhancementTrainer:
    def __init__(self, model, train_loader, val_loader, device='cuda', lr=1e-4):
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        self.model = model.to(self.device)
        self.train_loader = train_loader
        self.val_loader = val_loader
        
        # Optimizer & Loss
        self.optimizer = optim.Adam(self.model.parameters(), lr=lr)
        self.criterion = nn.L1Loss() # Configurable L1 or MSE
        
        # Phase 3 Enhancements: Scheduler and Progress Trackers
        self.scheduler = optim.lr_scheduler.ReduceLROnPlateau(self.optimizer, mode='min', factor=0.5, patience=3, verbose=True)
        self.best_val_loss = float('inf')
        self.early_stopping_patience = 7
        self.epochs_without_improvement = 0
        
    def train_epoch(self):
        self.model.train()
        total_loss = 0.0
        
        loop = tqdm(self.train_loader, desc="Training")
        for batch in loop:
            noisy_mag = batch['noisy_mag'].to(self.device)
            clean_mag = batch['clean_mag'].to(self.device)
            
            # Forward
            self.optimizer.zero_grad()
            enhanced_mag, _ = self.model(noisy_mag)
            
            # Loss
            loss = self.criterion(enhanced_mag, clean_mag)
            
            # Backward
            loss.backward()
            self.optimizer.step()
            
            total_loss += loss.item()
            loop.set_postfix(loss=loss.item())
            
        return total_loss / len(self.train_loader)

    def validate_epoch(self):
        self.model.eval()
        total_loss = 0.0
        
        with torch.no_grad():
            for batch in tqdm(self.val_loader, desc="Validation"):
                noisy_mag = batch['noisy_mag'].to(self.device)
                clean_mag = batch['clean_mag'].to(self.device)
                
                enhanced_mag, _ = self.model(noisy_mag)
                loss = self.criterion(enhanced_mag, clean_mag)
                
                total_loss += loss.item()
                
        return total_loss / len(self.val_loader)

    def train(self, num_epochs=50, save_dir='models/'):
        os.makedirs(save_dir, exist_ok=True)
        
        print(f"Starting Training on {self.device}...")
        for epoch in range(num_epochs):
            print(f"\\nEpoch {epoch+1}/{num_epochs}")
            
            train_loss = self.train_epoch()
            val_loss = self.validate_epoch()
            
            print(f"Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f}")
            
            # Phase 3 Scheduler step
            self.scheduler.step(val_loss)
            
            # Phase 3 Checkpointing & Early Stopping
            if val_loss < self.best_val_loss:
                self.best_val_loss = val_loss
                checkpoint_path = os.path.join(save_dir, 'unet_speech_enhancement.pt')
                torch.save(self.model.state_dict(), checkpoint_path)
                print(f"Saved new best model to {checkpoint_path}")
                self.epochs_without_improvement = 0
            else:
                self.epochs_without_improvement += 1
                if self.epochs_without_improvement >= self.早期_stopping_patience:
                    print("Early stopping triggered!")
                    break

# Example usage function for testing prototype (Phase 2)
def run_phase2_prototype(train_csv, dev_csv):
    from torch.utils.data import DataLoader
    
    # Restrict to first 5000 samples for prototype
    train_dataset = SpeechEnhancementDataset(train_csv, max_samples=5000)
    dev_dataset = SpeechEnhancementDataset(dev_csv)
    
    train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True, drop_last=True)
    val_loader = DataLoader(dev_dataset, batch_size=16, shuffle=False)
    
    model = UNet()
    trainer = SpeechEnhancementTrainer(model, train_loader, val_loader, lr=1e-4)
    trainer.train(num_epochs=10, save_dir='models/')
