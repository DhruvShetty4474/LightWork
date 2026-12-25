class_name VoiceData
extends Resource
## One person's recordings. Built by tools/audio, never synthesised.

## Models this voice suits. Empty suits any.
@export var bodies: Array[StringName] = []
## Said on arrival, or murmured every so often by something that isn't a customer.
@export var greet: Array[AudioStream] = []
@export var thanks: Array[AudioStream] = []
@export var refused: Array[AudioStream] = []
@export var gave_up: Array[AudioStream] = []
