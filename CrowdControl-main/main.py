# ------------------------------------------------ IMPORTS ------------------------------------------------

import numpy as np
import tensorflow as tf
import cv2
from sklearn.model_selection import train_test_split

print("TensorFlow Version:", tf.__version__)

# ---------------------------------------- DATASET & PREPROCESSING ----------------------------------------

PATH_OF_FILE = 'labels.csv'
PATH_OF_DATA = 'images/'

labels = []
images = []

with open(PATH_OF_FILE, 'r') as file:
    file = file.readlines()

for i in range(1, len(file)):
    img = cv2.imread(PATH_OF_DATA + file[i].split(",")[0], cv2.IMREAD_GRAYSCALE)
    if img is None:
        continue
    img = cv2.resize(img, (100, 100))
    img = img.flatten().astype('float32') / 255.0
    images.append(img)
    labels.append(int(file[i].split(",")[1]))

images = np.array(images)
labels = np.array(labels)

print("Images:", images.shape)
print("Labels:", labels.shape)

# ---------------------------------------------- AUTOENCODER ----------------------------------------------

autoencoder = tf.keras.Sequential([
    tf.keras.Input(shape=(10000,)),
    tf.keras.layers.Dense(5000, activation='relu'),
    tf.keras.layers.Dense(2500, activation='relu'),
    tf.keras.layers.Dense(5000, activation='relu'),
    tf.keras.layers.Dense(10000, activation='sigmoid')
])

autoencoder.compile(optimizer='adam', loss='mse')

print("Training Autoencoder...")
autoencoder.fit(images, images, epochs=20, batch_size=128)

# Encoder model (use 2500-unit bottleneck layer as encoded representation)
encoder = tf.keras.Model(
    inputs=autoencoder.inputs,
    outputs=autoencoder.layers[1].output
)

encoded = encoder.predict(images)

# reshape into CNN format
final = encoded.reshape((-1, 50, 50, 1))

print("Encoded:", final.shape)

# -------------------------------- CNN CLASSIFIER --------------------------------

train_data, test_data, train_labels, test_labels = train_test_split(
    final, labels, test_size=0.2, random_state=42
)

model = tf.keras.Sequential([
    tf.keras.Input(shape=(50, 50, 1)),
    tf.keras.layers.Conv2D(16, (5,5), activation='relu'),
    tf.keras.layers.MaxPool2D(),
    tf.keras.layers.Conv2D(32, (3,3), activation='relu'),
    tf.keras.layers.MaxPool2D(),
    tf.keras.layers.Flatten(),
    tf.keras.layers.Dense(128, activation='relu'),
    tf.keras.layers.Dense(1, activation='sigmoid')
])

model.compile(
    optimizer='adam',
    loss='binary_crossentropy',
    metrics=['accuracy']
)

print("Training CNN...")
model.fit(train_data, train_labels, epochs=10, batch_size=32)

loss, acc = model.evaluate(test_data, test_labels)
print("Accuracy:", acc * 100)