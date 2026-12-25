class_name Checkout
extends Node3D
## The till. Customers queue for it and put real goods on the counter; the player scans each one,
## takes the money and hands over the bag. Handing over the bag is what counts as serving somebody.

enum State {
	IDLE,
	APPROACHING,
	AWAITING_GOODS,
	SCANNING,
	PAYMENT_PENDING,
	PROCESSING,
	COMPLETED,
	CANCELLED,
	ERROR,
}

const GROUP: StringName = &"checkout"
const SPOT_GROUP: StringName = &"customer_spot"
const GOODS_GAP: float = 0.2
const GOODS_IN_ROW: int = 4
const SCAN_SECONDS: float = 0.28
const NOTES: Array[int] = [10, 5, 1]

## Seconds a card takes.
@export var card_seconds: float = 1.5
@export_range(0.0, 1.0) var card_decline_chance: float = 0.08
@export var drawer_travel: float = 0.34

var state: State = State.IDLE
var customer: Entity
var total: int = 0
## Cash handed over, and change counted out so far.
var tendered: int = 0
var change: int = 0

var _queue: Array[Entity] = []
var _waiting: Array[Product] = []
var _bagged: Array[Product] = []
var _pays_cash: bool = false
## Goods on their way to the counter or the bag.
var _slides: Array[Tween] = []
var _drawer_tween: Tween

@onready var goods_start: Marker3D = $GoodsStart
@onready var scan_point: Marker3D = $ScanPoint
@onready var bag: Node3D = $Bag
@onready var drawer: Node3D = $Drawer
@onready var clerk_display: Label3D = $ClerkDisplay
@onready var customer_display: Label3D = $CustomerDisplay
@onready var terminal: Interactable = $Terminal/Interactable
@onready var cash: StaticBody3D = $Cash
@onready var cash_label: Label3D = $Cash/Amount
@onready var tills: Array[Interactable] = [
	$Drawer/Ten/Interactable, $Drawer/Five/Interactable, $Drawer/One/Interactable
]


func _ready() -> void:
	add_to_group(GROUP)
	terminal.interacted.connect(func(_player: Node3D) -> void: _charge_card())
	(cash.get_node("Interactable") as Interactable).interacted.connect(
		func(_player: Node3D) -> void: _take_cash()
	)
	for i: int in tills.size():
		tills[i].interacted.connect(func(_player: Node3D) -> void: _count_change(NOTES[i]))
		tills[i].alt_interacted.connect(func(_player: Node3D) -> void: _count_change(-NOTES[i]))
	EventBus.shift_ended.connect(func(_survived: bool) -> void: _reset())
	_reset()


static func find(tree: SceneTree) -> Checkout:
	return tree.get_first_node_in_group(GROUP) as Checkout


# The queue

func join(entity: Entity) -> void:
	if not _queue.has(entity):
		_queue.append(entity)
	if _queue.size() == 1 and state == State.IDLE:
		_set_state(State.APPROACHING)


## 0 is the front. -1 is not in line.
func get_place(entity: Entity) -> int:
	return _queue.find(entity)


func get_spot(place: int) -> Vector3:
	var spots: Array[Node] = get_tree().get_nodes_in_group(SPOT_GROUP)
	return (spots[mini(place, spots.size() - 1)] as Node3D).global_position


func is_free() -> bool:
	return customer == null


# Being served

## The customer at the front puts everything on the counter. fuel is owed on top.
func receive(entity: Entity, goods: Array[Product], fuel: int, pays_cash: bool) -> void:
	customer = entity
	total = fuel
	_pays_cash = pays_cash
	_set_state(State.AWAITING_GOODS)
	for i: int in goods.size():
		var item: Product = goods[i]
		item.is_reserved = true
		item.takeover = _scan.bind(item)
		_waiting.append(item)
		item.release(get_tree().current_scene, item.global_transform)
		item.freeze = true
		var spot: Transform3D = goods_start.global_transform.translated_local(
			Vector3(-GOODS_GAP * floori(float(i) / GOODS_IN_ROW), 0.0, -GOODS_GAP * (i % GOODS_IN_ROW))
		)
		_slide(item, spot, 0.45, 0.35 * i, _on_put_down.bind(item))
	_update_customer()
	if goods.is_empty():
		_ask_for_money()


## The visit is over, however it went. Called by the director.
func finish(entity: Entity, was_served: bool) -> void:
	_queue.erase(entity)
	if entity != customer:
		return
	# Refused or left while things were still sliding about.
	for slide: Tween in _slides:
		slide.kill()
	_slides.clear()
	var paid_for: bool = was_served
	if paid_for:
		if not _bagged.is_empty() or not _waiting.is_empty():
			entity.hands.carry_bag()
		for item: Product in _bagged + _waiting:
			item.queue_free()
		EventBus.sale_completed.emit(total)
	else:
		_return_goods()
	_bagged.clear()
	_waiting.clear()
	customer = null
	_set_state(State.COMPLETED if paid_for else State.CANCELLED)
	_reset()


func _on_put_down(item: Product) -> void:
	AudioManager.play_at(&"place_" + item.get_sound(), item.global_position)
	item.interactable.prompt_text = "Scan %s   $%d" % [item.data.display_name, item.data.price]


func _scan(item: Product) -> void:
	if not _waiting.has(item) or not state in [State.AWAITING_GOODS, State.SCANNING]:
		return
	_waiting.erase(item)
	_bagged.append(item)
	item.interactable.can_interact = false
	item.collision_layer = 0
	total += item.data.price
	customer.attend()
	_set_state(State.SCANNING)
	var bag_spot: Transform3D = bag.global_transform.translated(Vector3.UP * 0.12)
	var tween: Tween = _slide(item, scan_point.global_transform, SCAN_SECONDS, 0.0, _beep)
	tween.tween_property(item, "global_transform", bag_spot.translated(Vector3.UP * 0.3), 0.2)
	tween.tween_property(item, "global_transform", bag_spot, 0.15)
	tween.tween_callback(_on_bagged.bind(item))
	bag.visible = true


func _beep() -> void:
	AudioManager.play_at(&"beep", scan_point.global_position)


func _on_bagged(item: Product) -> void:
	item.visible = false
	AudioManager.play_at(&"bag_rustle", bag.global_position)
	if _waiting.is_empty() and state == State.SCANNING:
		_ask_for_money()


func _ask_for_money() -> void:
	if total <= 0:
		_paid()
		return
	_set_state(State.PAYMENT_PENDING)
	if not _pays_cash:
		terminal.can_interact = true
		terminal.prompt_text = "Take card payment   $%d" % total
		return
	# People hand over the nearest note they have, now and then the exact money.
	var round_to: int = [1, 5, 10, 20].pick_random() as int
	tendered = ceili(float(total) / round_to) * round_to
	cash_label.text = "$%d" % tendered
	(cash.get_node("Interactable") as Interactable).prompt_text = "Take $%d" % tendered
	cash.visible = true
	cash.process_mode = Node.PROCESS_MODE_INHERIT
	(cash.get_node("CollisionShape3D") as CollisionShape3D).set_deferred("disabled", false)
	AudioManager.play_at(&"bill", cash.global_position)


func _charge_card() -> void:
	if state != State.PAYMENT_PENDING and state != State.ERROR:
		return
	terminal.can_interact = false
	customer.attend()
	_set_state(State.PROCESSING)
	AudioManager.play_at(&"key_press", terminal.get_parent().global_position)
	var paying: Entity = customer
	await get_tree().create_timer(card_seconds, false).timeout
	if customer != paying or state != State.PROCESSING:
		return
	if randf() < card_decline_chance:
		AudioManager.play_at(&"beep_error", terminal.get_parent().global_position)
		_set_state(State.ERROR)
		clerk_display.text = "DECLINED\nTRY AGAIN"
		terminal.can_interact = true
		terminal.prompt_text = "Try the card again   $%d" % total
		return
	AudioManager.play_at(&"beep_ok", terminal.get_parent().global_position)
	_paid()


func _take_cash() -> void:
	if state != State.PAYMENT_PENDING:
		return
	_hide_cash()
	customer.attend()
	AudioManager.play_at(&"bill", cash.global_position)
	_open_drawer(true)
	_set_state(State.PROCESSING)
	if tendered == total:
		_paid()
		return
	for i: int in tills.size():
		tills[i].can_interact = true
	_show_change()


func _count_change(amount: int) -> void:
	if state != State.PROCESSING and state != State.ERROR:
		return
	change = maxi(change + amount, 0)
	AudioManager.play_at(&"bill" if absi(amount) > 1 else &"coin", drawer.global_position)
	_set_state(State.PROCESSING)
	_show_change()


func _show_change() -> void:
	clerk_display.text = "CHANGE DUE  $%d\nCOUNTED  $%d" % [tendered - total, change]
	for i: int in tills.size():
		tills[i].prompt_text = "Count out $%d" % NOTES[i]
		tills[i].alt_prompt_text = "Put $%d back" % NOTES[i] if change >= NOTES[i] else ""
	_update_customer()


## The player offers what they counted. Too little is refused; too much comes out of their pay.
func _give_change() -> void:
	var due: int = tendered - total
	if change < due:
		AudioManager.play_at(&"beep_error", global_position)
		_set_state(State.ERROR)
		clerk_display.text = "SHORT BY $%d" % (due - change)
		customer.sounds.complain()
		return
	if change > due:
		ShiftManager.add_pay(due - change)
		EventBus.message_shown.emit("You gave $%d too much. It comes out of your pay." % (change - due))
	AudioManager.play_at(&"coin", global_position)
	_paid()


func _paid() -> void:
	_open_drawer(false)
	for till: Interactable in tills:
		till.can_interact = false
	AudioManager.play_at(&"receipt", global_position)
	_set_state(State.COMPLETED)


## What pressing the key on the customer does at this point.
func serve(entity: Entity) -> void:
	if entity != customer:
		return
	if state == State.COMPLETED:
		EventBus.player_action.emit(Responses.SERVE, entity)
	elif tendered > total and state in [State.PROCESSING, State.ERROR]:
		_give_change()


func _update_customer() -> void:
	if customer == null:
		return
	var prompt: String = ""
	if state == State.COMPLETED:
		prompt = "Hand over the bag" if not _bagged.is_empty() else "Say goodbye"
	elif tendered > total and state in [State.PROCESSING, State.ERROR]:
		prompt = "Give $%d change" % change
	customer.interactable.prompt_text = prompt


func _set_state(new_state: State) -> void:
	state = new_state
	match state:
		State.IDLE:
			clerk_display.text = "READY"
			customer_display.text = "WELCOME"
		State.APPROACHING:
			clerk_display.text = "CUSTOMER"
		State.AWAITING_GOODS, State.SCANNING:
			clerk_display.text = "TOTAL  $%d\nTO SCAN  %d" % [total, _waiting.size()]
			customer_display.text = "$%d" % total
		State.PAYMENT_PENDING:
			clerk_display.text = "TOTAL  $%d\n%s" % [total, "CASH" if _pays_cash else "CARD"]
			customer_display.text = "PAY $%d" % total
		State.PROCESSING:
			clerk_display.text = "PLEASE WAIT"
		State.COMPLETED:
			clerk_display.text = "PAID  $%d" % total
			customer_display.text = "THANK YOU"
		State.CANCELLED:
			clerk_display.text = "CANCELLED"
	_update_customer()
	EventBus.checkout_changed.emit(state)


func _reset() -> void:
	total = 0
	tendered = 0
	change = 0
	bag.visible = false
	terminal.can_interact = false
	_hide_cash()
	_open_drawer(false)
	for till: Interactable in tills:
		till.can_interact = false
	_queue = _queue.filter(func(entity: Variant) -> bool: return is_instance_valid(entity))
	_set_state(State.IDLE if _queue.is_empty() else State.APPROACHING)


func _hide_cash() -> void:
	cash.visible = false
	(cash.get_node("CollisionShape3D") as CollisionShape3D).set_deferred("disabled", true)


func _open_drawer(is_open: bool) -> void:
	var target: float = -drawer_travel if is_open else 0.0
	if is_equal_approx(drawer.position.x, _drawer_home() + target):
		return
	AudioManager.play_at(&"till_open" if is_open else &"till_close", drawer.global_position)
	if _drawer_tween != null:
		_drawer_tween.kill()
	_drawer_tween = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_drawer_tween.tween_property(drawer, "position:x", _drawer_home() + target, 0.3)


func _drawer_home() -> float:
	return (drawer.get_meta(&"home", drawer.position.x)) as float


## Refused goods stay behind on the counter, for somebody to put away.
func _return_goods() -> void:
	for item: Product in _bagged + _waiting:
		if not is_instance_valid(item):
			continue
		item.visible = true
		item.is_reserved = false
		item.takeover = Callable()
		item.interactable.prompt_text = "Pick up " + item.get_label()
		var spot: Variant = Placement.find_spot(get_world_3d(), item, goods_start.global_position, goods_start.global_rotation.y + PI * 0.5, 14)
		item.release(
			get_tree().current_scene,
			spot as Transform3D if spot != null else goods_start.global_transform.translated(Vector3.UP * 0.15)
		)
		# Its new place only counts for the next one once physics has seen it.
		PhysicsServer3D.body_set_state(item.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, item.global_transform)


func _slide(item: Product, spot: Transform3D, seconds: float, delay: float, done: Callable) -> Tween:
	var tween: Tween = item.create_tween().set_trans(Tween.TRANS_SINE)
	if delay > 0.0:
		tween.tween_interval(delay)
	tween.tween_property(item, "global_transform", spot, seconds)
	tween.tween_callback(done)
	_slides.append(tween)
	return tween
