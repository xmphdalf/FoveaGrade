# AI pipeline

This covers how an image becomes a grade and a heatmap, and the decisions behind it. Commands
for training are in [ml/README.md](../ml/README.md).

The code is split in two on purpose. `ml/` is everything needed to train and evaluate a model;
it runs offline, usually on a Kaggle GPU. `backend/app/ai/` is the small part that runs
inside the web app. The only things passed from one to the other are the weights file
(`best.pt`) and `model_card.json`.

## Classes

Model output index 0 to 4 maps to the five standard DR grades: No DR, Mild, Moderate, Severe,
Proliferative. The list is defined in `backend/app/ai/labels.py` and `ml/foveagrade_ml/config.py`.
They must stay identical.

## Preprocessing

Both training and the web app:

1. convert to RGB,
2. crop the black border around the retina,
3. resize to a square with bilinear filtering: 300x300 for EfficientNet-B3, 224x224 for B0,
4. scale pixel values to 0-1,
5. normalise with the ImageNet mean and standard deviation.

Cropping gives the retina more of the limited pixels, which matters because the early signs of
DR are tiny. The image size and whether to crop are stored in `model_card.json`, so the web app
always prepares images the way the loaded model was trained.

This matches what the pretrained weights expect. A backend test
(`test_training_and_serving_preprocessing_match`) feeds the same image through both code paths
and fails if the results differ, because a silent mismatch here would make a good model look
bad in the app.

Training adds random flips, rotations up to 20 degrees and small brightness/contrast changes. These
are applied only to training images, never at evaluation or in the app.

Other fundus-specific steps, such as Ben Graham's contrast normalisation, have not been added.
If experiments show they help, they must be added to both
`ml/foveagrade_ml/transforms.py` and `backend/app/ai/preprocessing.py`.

## Model

EfficientNet-B3 from torchvision with ImageNet weights, with the smaller EfficientNet-B0 as the
baseline to compare it against. Which one to use is decided on the validation split. The original
1000-class head is replaced with dropout (0.3) and a linear layer to 5 outputs.

Training (`ml/train.py`):

- First 2 epochs: only the new head is trained, so the random head does not wreck the
  pretrained features. After that the whole network is trained.
- AdamW, learning rate 3e-4 with cosine decay, batch size 32 by default.
- Cross-entropy weighted by inverse class frequency, because DR datasets are dominated by
  grade 0.
- After each epoch, quadratic weighted kappa is measured on the validation set and the best
  epoch is kept. Kappa suits graded labels: predicting Mild for a Moderate image is penalised less than
  predicting No DR.
- Training stops early if kappa has not improved for 4 epochs.

## Splitting the data

Before splitting, `ml/split_data.py` removes byte-identical copies of the same image, so a copy
cannot sit in both train and test. Copies that carry different grades are all removed.

`ml/split_data.py` makes one fixed 70/15/15 split, stratified by grade, and saves it to a CSV,
so every training run and the final evaluation use the same images. When the label file has a
`patient_id` column, all images of a patient go to the same split. Without that, the two eyes of
one patient can end up in train and test, which inflates test scores (a common form of data leakage). APTOS 2019 does not provide patient ids; EyePACS does.

## Evaluation

`ml/evaluate.py` runs once on the test split after training is finished, and reports accuracy,
precision, recall and F1 per class and macro-averaged, quadratic weighted kappa, the confusion
matrix, and sensitivity and specificity for referable DR (grade 2 or above). It also times
inference per image. The headline numbers are copied into `model_card.json`, which the admin
dashboard displays.

## Results

Both networks were trained on the same APTOS 2019 split (2,452 training images) and compared on
the 526 validation images:

| Network | Kappa | Accuracy | Macro F1 | Best epoch |
| --- | --- | --- | --- | --- |
| EfficientNet-B0 | 0.887 | 0.816 | 0.656 | 9 of 13 |
| EfficientNet-B3 | 0.903 | 0.837 | 0.669 | 14 of 15 |

B3 was chosen, then scored once on the 526 test images: kappa 0.913, accuracy 0.838, macro F1
0.710. The full scores are in `ml/results/aptos_efficientnet_b3/`.

- Most errors are one grade off. None of the 67 severe or proliferative test images was graded
  No DR, and two were graded Mild.
- 30 of the 205 test images at grade 2 or above were graded below 2, most of them moderate
  cases graded Mild.
- B3 reached 96% accuracy on its training images, so it overfits. More data, for example
  pretraining on EyePACS, is the most promising next step.
- The split is random within one dataset, so these numbers say nothing about other hospitals
  or cameras.

## Inference in the app

`backend/app/ai/inference.py` has two predictors behind one interface:

- `StubPredictor` (default, `AI_BACKEND=stub`) returns made-up probabilities derived from the
  image's pixels, so the same image always gets the same answer. It exists so the rest of the
  app can be built and tested without a model. Its results are flagged everywhere.
- `TorchPredictor` (`AI_BACKEND=torch`) rebuilds the network from `model_def.py`, loads
  `best.pt`, and reads `model_card.json` for the network, image preparation, version and test
  metrics.

The predictor is created once when the backend starts.

## Grad-CAM

`backend/app/ai/gradcam.py`, computed for the predicted class on every real analysis:

1. Hooks on the last convolutional block (`features.8`; a 7x7 feature map for B0, 10x10 for B3)
   record its activations on the forward pass and their gradients on the backward pass.
2. The score of the predicted class is back-propagated.
3. Each of the block's channels is weighted by the average of its gradient. The weighted sum,
   with negative values set to zero, is the class activation map.
4. The map is normalised to 0-1, scaled up to the part of the photo the model saw, coloured with OpenCV's JET
   colour map, and blended with the photo (40% heatmap, 60% photo) for the overlay.

Red and yellow areas are where the evidence for the predicted grade came from. Because the map
starts that small it is coarse; it points at regions, it does not outline individual lesions. Keep
that in mind whenever the heatmap is shown.

The model is shared between requests and Grad-CAM attaches hooks to it, so prediction and
Grad-CAM each hold a lock while they run.

During development the implementation was checked on a network trained briefly on synthetic
images where a white square's position decided the class. The Grad-CAM peak landed
on the square in four of the five classes even though the network was barely trained. This
says nothing about medical usefulness; it only shows the hooks and maths are wired correctly.
