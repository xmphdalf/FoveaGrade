# Dataset card

The data behind the model in `results/aptos_efficientnet_b3/`.

| Item | Value |
| --- | --- |
| Dataset name and source (URL, licence) | APTOS 2019 Blindness Detection, https://www.kaggle.com/c/aptos2019-blindness-detection. Competition rules: non-commercial use, academic research and education only; the data must not be redistributed |
| Number of images | 3,662 labelled; 3,504 used after removing 96 duplicates and 62 copies with conflicting grades |
| Class distribution (grades 0-4) | Labelled: 1805 / 370 / 999 / 193 / 295. Used: 1796 / 338 / 922 / 177 / 271 |
| Image format and typical resolution | PNG, various sizes and cameras |
| Label definitions used | 0 No DR, 1 Mild, 2 Moderate, 3 Severe, 4 Proliferative DR, rated by a clinician |
| Patient ids available? How the split avoids leakage | No patient ids. Byte-identical files are removed before splitting, but two eyes of one patient, or resized copies, can still be in different splits |
| Train / validation / test split | 2,452 / 526 / 526, stratified by grade, seed 42 |
| Preprocessing | Black border cropped, resized to 300x300 (B3) or 224x224 (B0), ImageNet normalisation |
| Data augmentation | Flips, rotation up to 20 degrees, small brightness, contrast and saturation changes; training only |
| Known limitations (devices, population, label noise) | One hospital network in India; no external test set; few severe cases (177); the conflicting copies show that some labels are unreliable |
