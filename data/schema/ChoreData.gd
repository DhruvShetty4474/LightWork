class_name ChoreData
extends Resource
## One job on the night's to-do list. Files in data/chores are found automatically.

enum Kind {
	SPOTS,  ## Done at every ChoreSpot with this id.
	RESTOCK,  ## Put goods on the shelves.
	SPILLS,  ## Mop up what is on the floor.
	CARTONS,  ## Throw empty cartons away.
}
enum Area { INSIDE, OUTSIDE, WOODS }

const FOLDER: String = "res://data/chores"

@export var id: StringName
@export var title: String
## Shown under the title until it is done.
@export var hint: String
@export var kind: Kind = Kind.SPOTS
@export var area: Area = Area.INSIDE
## How often it has to be done. Ignored by SPOTS, which counts its places.
@export var amount: int = 1
@export var pay: int = 8
@export var weight: float = 1.0
## On the list every night.
@export var always: bool = false


static func load_all() -> Array[ChoreData]:
	var found: Array[ChoreData] = []
	for file: String in ResourceLoader.list_directory(FOLDER):
		var chore: ChoreData = load(FOLDER.path_join(file)) as ChoreData
		if chore != null:
			found.append(chore)
	return found
