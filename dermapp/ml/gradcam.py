import numpy as np
import tensorflow as tf
import cv2
from PIL import Image

def get_last_conv_layer(model):
    for layer in reversed(model.layers):
        if len(layer.output_shape) == 4:
            return layer.name
    raise ValueError("Could not find a convolutional layer.")

def generate_heatmap(model, img_array):
    last_conv_layer_name = get_last_conv_layer(model)
    grad_model = tf.keras.models.Model(
        inputs=[model.inputs], outputs=[model.get_layer(last_conv_layer_name).output, model.output]
    )

    with tf.GradientTape() as tape:
        last_conv_layer_output, preds = grad_model(img_array)
        pred_index = tf.argmax(preds[0])
        class_channel = preds[:, pred_index]

    grads = tape.gradient(class_channel, last_conv_layer_output)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    last_conv_layer_output = last_conv_layer_output[0]
    heatmap = last_conv_layer_output @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)

    heatmap = tf.maximum(heatmap, 0)
    max_val = tf.math.reduce_max(heatmap)
    if max_val > 0:
        heatmap = heatmap / max_val
    return heatmap.numpy()

def save_gradcam_image(pil_image, heatmap, save_path):
    heatmap = np.uint8(255 * heatmap)
    jet = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
    
    img = np.array(pil_image.convert("RGB"))
    jet = cv2.resize(jet, (img.shape[1], img.shape[0]))
    jet = cv2.cvtColor(jet, cv2.COLOR_BGR2RGB)
    
    superimposed_img = jet * 0.4 + img
    superimposed_img = np.clip(superimposed_img, 0, 255).astype("uint8")
    
    final_img = Image.fromarray(superimposed_img)
    final_img.save(save_path)
