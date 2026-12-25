class_name CustomerBehaviour
extends EntityBehaviour
## Shops like a person: picks things off the shelves, queues, pays and leaves. Every product it
## handles is a real one. Aliens run exactly the same errands.

enum Step { SHOP, REACH, INSPECT, RETURN, QUEUE, SERVED }

## When in the reaching movement the hand arrives, and how long it takes in all.
const GRAB_SECONDS: float = 1.7
const REACH_SECONDS: float = 3.2
const DOOR_SECONDS: float = 0.7
const FUEL_PRICES: Array[int] = [20, 30, 40, 50]
## Gives up looking after this many shelves beyond the shopping list.
const SPARE_TRIES: int = 3

var _step: Step = Step.SHOP
var _profile: CustomerProfile
var _stock: StoreStock
var _checkout: Checkout
var _wanted: int = 0
var _spent: int = 0
var _fuel: int = 0
var _shelf: ProductShelf
var _visited: Array[ProductShelf] = []
var _timer: float = 0.0
var _queued: float = 0.0
var _place: int = -1


func enter(entity: Entity) -> void:
	_profile = entity.profile
	_stock = StoreStock.find(entity.get_tree())
	_checkout = Checkout.find(entity.get_tree())
	speed = _profile.walk_speed
	_wanted = randi_range(_profile.min_items, _profile.max_items)
	if randf() < _profile.fuel_chance:
		_wanted = 0
		_fuel = FUEL_PRICES.pick_random() as int
	_shop_on(entity)


func tick(entity: Entity, player: Player, delta: float, _dangerous: bool) -> void:
	_timer -= delta
	match _step:
		Step.SHOP:
			if not entity.is_moving() and entity.has_arrived():
				_start_reach(entity)
		Step.REACH:
			if _timer <= REACH_SECONDS - GRAB_SECONDS and entity.hands.held == null:
				_grab(entity)
			if _timer <= 0.0:
				_step = Step.INSPECT
				_timer = _profile.inspect_seconds * randf_range(0.6, 1.4)
		Step.INSPECT:
			if _timer <= 0.0:
				_decide(entity)
		Step.RETURN:
			if _timer <= 0.0:
				_shop_on(entity)
		Step.QUEUE:
			_wait_in_line(entity, delta)
		Step.SERVED:
			entity.face(player.global_position)


func leave(entity: Entity) -> void:
	_stock.release(entity)
	entity.set_waiting(false)
	# Whatever it never paid for stays in the store.
	entity.hands.drop_all(entity.get_tree().current_scene)
	for connection: Dictionary in entity.arrived.get_connections():
		entity.arrived.disconnect(connection["callable"] as Callable)
	entity.arrived.connect(entity.queue_free, CONNECT_ONE_SHOT)
	entity.move_to(entity.find_point(spawn_group), speed)


## Off to the next shelf, or to the till with what there is.
func _shop_on(entity: Entity) -> void:
	_stock.release(entity)
	_shelf = null
	if entity.hands.goods.size() < _wanted and _visited.size() < _wanted + SPARE_TRIES:
		_shelf = _stock.suggest(_profile, _profile.budget - _spent, _visited)
	if _shelf == null:
		_finish_shopping(entity)
		return
	_visited.append(_shelf)
	_stock.claim(_shelf, entity)
	_step = Step.SHOP
	entity.move_to(_shelf.get_stand_point(), speed)


func _finish_shopping(entity: Entity) -> void:
	if entity.hands.goods.is_empty() and _fuel == 0:
		if entity.data.is_human():
			entity.give_up(&"nothing")
			return
		# Whatever it came for, it wasn't the shopping.
		_fuel = FUEL_PRICES.pick_random() as int
	_step = Step.QUEUE
	_checkout.join(entity)


func _start_reach(entity: Entity) -> void:
	_step = Step.REACH
	_timer = REACH_SECONDS
	entity.face(_shelf.global_position)
	if _shelf.door != null:
		_shelf.door.open()
		_timer += DOOR_SECONDS
	entity.visual.perform(&"take")


func _grab(entity: Entity) -> void:
	var from: Vector3 = _shelf.global_position
	var item: Product = _shelf.take_unit()
	if item == null:
		# Somebody got there first.
		_shop_on(entity)
		return
	item.is_reserved = true
	entity.hands.hold(item)
	AudioManager.play_at(&"pick_" + item.get_sound(), from)


func _decide(entity: Entity) -> void:
	var item: Product = entity.hands.held
	if item == null:
		_shop_on(entity)
	elif randf() < _profile.drop_chance:
		_fumble(entity)
	elif randf() < _profile.change_mind_chance:
		_put_back(entity)
	else:
		_spent += item.data.price
		entity.hands.put_in_basket()
		_shop_on(entity)


func _put_back(entity: Entity) -> void:
	var item: Product = entity.hands.let_go()
	if _shelf.add_unit(item.data):
		AudioManager.play_at(&"place_" + item.get_sound(), _shelf.global_position)
		item.queue_free()
	else:
		item.is_reserved = false
		item.release(entity.get_tree().current_scene, item.global_transform)
	_step = Step.RETURN
	_timer = 0.8


func _fumble(entity: Entity) -> void:
	var item: Product = entity.hands.let_go()
	item.is_reserved = false
	item.release(
		entity.get_tree().current_scene, item.global_transform, -entity.global_basis.z * 0.4 + Vector3.UP * 0.5
	)
	_step = Step.RETURN
	_timer = 1.6
	if randf() < _profile.tidy_chance:
		_timer = 3.4
		entity.visual.perform(&"take")
		# Breakables may not have survived the fall, and the clerk may be quicker.
		entity.get_tree().create_timer(1.8, false).timeout.connect(_pick_up_again.bind(entity, weakref(item)))


func _pick_up_again(entity: Entity, dropped: WeakRef) -> void:
	var item: Product = dropped.get_ref() as Product
	if item == null or item.is_queued_for_deletion() or item.is_held or not is_instance_valid(entity):
		return
	if _step != Step.RETURN or entity.hands.held != null:
		return
	item.is_reserved = true
	entity.hands.hold(item)
	_spent += item.data.price
	entity.hands.put_in_basket()


func _wait_in_line(entity: Entity, delta: float) -> void:
	var place: int = _checkout.get_place(entity)
	if place != _place:
		_place = place
		entity.move_to(_checkout.get_spot(place), speed)
		return
	if entity.is_moving() or not entity.has_arrived():
		return
	entity.face(_checkout.global_position if place == 0 else _checkout.get_spot(place - 1))
	if place == 0 and _checkout.is_free():
		_step = Step.SERVED
		var pays_cash: bool = _profile.payment == CustomerProfile.Payment.CASH
		if _profile.payment == CustomerProfile.Payment.EITHER:
			pays_cash = randf() < 0.5
		_checkout.receive(entity, entity.hands.take_goods(), _fuel, pays_cash)
		entity.set_waiting(true)
		entity.visual.reach()
		entity.sounds.greet()
		return
	_queued += delta
	if _queued > _profile.queue_patience and entity.data.is_human():
		entity.give_up(&"queue")
