"""Runtime AI pipeline used by the API: validation -> preprocessing -> inference -> Grad-CAM.

With AI_BACKEND=stub (the default) a placeholder predictor is used so the web app works
without a model. With AI_BACKEND=torch the EfficientNet-B0 trained in ml/ is loaded.
"""
