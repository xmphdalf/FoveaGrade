# AI pipeline

This covers how an image becomes a grade and a heatmap, and the decisions behind it. Commands
for training are in [ml/README.md](../ml/README.md).

The code is split in two on purpose. `ml/` is everything needed to train and evaluate a model;
it is only run by us, usually on a Kaggle GPU. `backend/app/ai/` is the small part that runs
inside the web app. The only things passed from one to the other are the weights file
(`best.pt`) and `model_card.json`.

## Classes

Model output index 0 to 4 maps to the SRD's five categories: No DR, Mild, Moderate, Severe,
Proliferative. The list is defined in `backend/app/ai/labels.py` and `ml/retinasense_ml/config.py`.
They must stay identical.

## Preprocessing

Both training and the web app:

1. convert to RGB,
2. resize to 224x224 with bilinear filtering,
3. scale pixel values to 0-1,
4. normalise with the ImageNet mean and standard deviation.

This matches what EfficientNet-B0's pretrained weights expect. A backend test
(`test_training_and_serving_preprocessing_match`) feeds the same image through both code paths
and fails if the results differ, because a silent mismatch here would make a good model look
bad in the app.

Training adds random flips, rotations up to 20 degrees and small brightness/contrast changes. These
are applied only to training images, never at evaluation or in the app.

We have not added fundus-specific steps such as cropping the black border or Ben Graham's
contrast normalisation. If experiments show they help, they must be added to both
`ml/retinasense_ml/transforms.py` and `backend/app/ai/preprocessing.py`.

## Model

EfficientNet-B0 from torchvision with ImageNet weights, which the SRD suggests. The original
1000-class head is replaced with dropout (0.3) and a linear layer to 5 outputs.

Training (`ml/train.py`):

- First 2 epochs: only the new head is trained, so the random head does not wreck the
  pretrained features. After that the whole network is trained.
- AdamW, learning rate 3e-4 with cosine decay, batch size 32.
- Cross-entropy weighted by inverse class frequency, because DR datasets are dominated by
  grade 0.
- After each epoch we measure quadratic weighted kappa on the validation set and keep the best
  epoch. Kappa suits graded labels: predicting Mild for a Moderate image is penalised less than
  predicting No DR.
- Training stops early if kappa has not improved for 4 epochs.

## Splitting the data

`ml/split_data.py` makes one fixed 70/15/15 split, stratified by grade, and saves it to a CSV,
so every training run and the final evaluation use the same images. When the label file has a
`patient_id` column, all images of a patient go to the same split. Without that, the two eyes of
one patient can end up in train and test, which inflates test scores (the data leakage the SRD
warns about in section 21). APTOS 2019 does not provide patient ids; EyePACS does.

## Evaluation

`ml/evaluate.py` runs once on the test split after training is finished, and reports accuracy,
precision, recall and F1 per class and macro-averaged, quadratic weighted kappa, the confusion
matrix, and sensitivity and specificity for referable DR (grade 2 or above). It also times
inference per image. The headline numbers are copied into `model_card.json`, which the admin
dashboard displays.

## Inference in the app

`backend/app/ai/inference.py` has two predictors behind one interface:

- `StubPredictor` (default, `AI_BACKEND=stub`) returns made-up probabilities derived from the
  image's pixels, so the same image always gets the same answer. It exists so the rest of the
  app can be built and tested without a model. Its results are flagged everywhere.
- `TorchPredictor` (`AI_BACKEND=torch`) rebuilds the network from `model_def.py`, loads
  `best.pt`, and reads `model_card.json` for the version and test metrics.

The predictor is created once when the backend starts.

## Grad-CAM

`backend/app/ai/gradcam.py`, computed for the predicted class on every real analysis:

1. Hooks on the last convolutional block (`features.8`, a 7x7 feature map for a 224 input)
   record its activations on the forward pass and their gradients on the backward pass.
2. The score of the predicted class is back-propagated.
3. Each of the block's channels is weighted by the average of its gradient. The weighted sum,
   with negative values set to zero, is the class activation map.
4. The 7x7 map is scaled up to the photo's size, normalised to 0-1, coloured with OpenCV's JET
   colour map, and blended with the photo (40% heatmap, 60% photo) for the overlay.

Red and yellow areas are where the evidence for the predicted grade came from. Because the map
starts at 7x7 it is coarse; it points at regions, it does not outline individual lesions. We
should say this whenever we show it.

The model is shared between requests and Grad-CAM attaches hooks to it, so prediction and
Grad-CAM each hold a lock while they run.

During development the implementation was checked on a network trained briefly on synthetic
images where a white square's position decided the class. The Grad-CAM peak landed
on the square in four of the five classes even though the network was barely trained. This
says nothing about medical usefulness; it only shows the hooks and maths are wired correctly.
