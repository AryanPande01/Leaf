from tensorflow import keras

# load model
model = keras.models.load_model("plantvillage_mobilenetv2.keras")

# show model structure
model.summary()