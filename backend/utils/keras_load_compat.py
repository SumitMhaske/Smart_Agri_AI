"""
Load Keras .h5 models saved with newer Keras/TF that add `quantization_config` on layers.
Older TensorFlow builds reject that keyword when deserializing — strip it via thin subclasses.
"""

from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any

from tensorflow import keras


def _drop_qat_kwargs(kwargs: dict) -> dict:
    out = {**kwargs}
    out.pop("quantization_config", None)
    return out


def _compat_layer(layer_cls: type) -> type:
    """Return a subclass that ignores `quantization_config` (and similar) on load."""

    class CompatLayer(layer_cls):  # type: ignore[misc,valid-type]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **_drop_qat_kwargs(kwargs))

    CompatLayer.__name__ = layer_cls.__name__
    CompatLayer.__qualname__ = layer_cls.__qualname__
    return CompatLayer


def build_disease_model_custom_objects() -> dict[str, type]:
    """Maps serialized layer class names -> compatible layer classes."""
    layers = keras.layers
    names = (
        "Dense",
        "Conv2D",
        "DepthwiseConv2D",
        "SeparableConv2D",
        "ReLU",
        "Activation",
    )
    out: dict[str, type] = {}
    for name in names:
        if hasattr(layers, name):
            cls = getattr(layers, name)
            if isinstance(cls, type):
                out[name] = _compat_layer(cls)
    return out


def load_keras_h5(path: Path) -> keras.Model:
    """Load SavedModel/HDF5 with QAT-related kwargs stripped from layers."""
    custom_objects = build_disease_model_custom_objects()
    load_kwargs: dict[str, Any] = {"compile": False, "custom_objects": custom_objects}
    sig = inspect.signature(keras.models.load_model)
    if "safe_mode" in sig.parameters:
        load_kwargs["safe_mode"] = False

    try:
        return keras.models.load_model(str(path), **load_kwargs)
    except TypeError:
        load_kwargs.pop("safe_mode", None)
        return keras.models.load_model(str(path), **load_kwargs)
