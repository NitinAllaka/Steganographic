import nbformat

def fix_notebook(notebook_path):
    with open(notebook_path, 'r', encoding='utf-8') as f:
        nb = nbformat.read(f, as_version=4)
        
    for cell in nb.cells:
        if cell.cell_type == 'code':
            if 'clean_train = sorted(glob.glob(os.path.join(base_path, "clean/train/*.wav")))' in cell.source:
                cell.source = """base_path = "D:/project/processed"

def get_aligned_pairs(split):
    noisy = sorted(glob.glob(os.path.join(base_path, f"noisy/{split}/*.wav")))
    clean_files_set = set(os.path.basename(c) for c in glob.glob(os.path.join(base_path, f"clean/{split}/*.wav")))
    clean_aligned = []
    noisy_aligned = []
    
    # Sort set by length descending, so we match longest prefix first
    clean_files_sorted = sorted(list(clean_files_set), key=len, reverse=True)
    
    for n in noisy:
        name = os.path.basename(n)
        for c in clean_files_sorted:
            if name.startswith(c.replace(".wav", "")):
                clean_aligned.append(os.path.join(base_path, f"clean/{split}", c))
                noisy_aligned.append(n)
                break
    return clean_aligned, noisy_aligned

clean_train, noisy_train = get_aligned_pairs("train")
clean_dev, noisy_dev = get_aligned_pairs("dev")
clean_test, noisy_test = get_aligned_pairs("test")

print("========== DATASET SUMMARY ==========")
print("Train samples:", len(clean_train))
print("Dev samples:", len(clean_dev))
print("Test samples:", len(clean_test))

assert len(clean_train) == len(noisy_train)
assert len(clean_dev) == len(noisy_dev)
assert len(clean_test) == len(noisy_test)
print("Clean and Noisy pairs verified ✔")"""
                
    with open(notebook_path, 'w', encoding='utf-8') as f:
        nbformat.write(nb, f)
        
    print("Notebook updated.")

if __name__ == '__main__':
    fix_notebook("d:/project/major/total/train_segan.ipynb")
