class_name BookUI
extends CanvasLayer
## Two-page reader shared by the Rule Book and the player's diary.

const RULE_FONT: Font = preload("res://assets/fonts/ReenieBeanie.ttf")
const DIARY_FONT: Font = preload("res://assets/fonts/CoveredByYourGrace.ttf")
const RULES_PER_PAGE: int = 2
const MIN_FONT_SIZE: int = 16

var _pages: Array[String] = []
var _spread: int = 0
var _font: Font
var _font_size: int = 30

@onready var root: Control = $Root
@onready var cover: Panel = $Root/Cover
@onready var texts: Array[RichTextLabel] = [$Root/Left/Text, $Root/Right/Text]
@onready var papers: Array[ColorRect] = [$Root/Left, $Root/Right]
@onready var hint: Label = $Root/Hint


func _ready() -> void:
	EventBus.rule_book_opened.connect(_on_rule_book_opened)
	EventBus.diary_opened.connect(_on_diary_opened)
	EventBus.reading_closed.connect(root.hide)


func _unhandled_input(event: InputEvent) -> void:
	if not root.visible:
		return
	if event.is_action_pressed("move_right"):
		_turn(1)
	elif event.is_action_pressed("move_left"):
		_turn(-1)


func _turn(direction: int) -> void:
	var last: int = ceili(_pages.size() / 2.0) - 1
	var before: int = _spread
	_spread = clampi(_spread + direction, 0, last)
	if _spread != before:
		AudioManager.play_ui(&"page")
	for side: int in 2:
		var index: int = _spread * 2 + side
		_write(texts[side], _pages[index] if index < _pages.size() else "")
		(papers[side].material as ShaderMaterial).set_shader_parameter("page_seed", index * 7.3 + 1.0)
	hint.text = "[%s] / [%s] Turn page   %d/%d        [%s] Close" % [
		Settings.key_name(&"move_left"), Settings.key_name(&"move_right"), _spread + 1, last + 1,
		Settings.key_name(&"interact")
	]


## Shrinks the writing until the page fits, as anyone running out of paper would.
func _write(label: RichTextLabel, text: String) -> void:
	label.add_theme_font_override("normal_font", _font)
	var size: int = _font_size
	label.text = text
	label.add_theme_font_size_override("normal_font_size", size)
	while label.get_content_height() > label.size.y and size > MIN_FONT_SIZE:
		size -= 1
		label.add_theme_font_size_override("normal_font_size", size)


func _open(pages: Array[String], font: Font, font_size: int, cover_color: Color, stain: float) -> void:
	_pages = pages
	_font = font
	_font_size = font_size
	_spread = 0
	(cover.get_theme_stylebox("panel") as StyleBoxFlat).bg_color = cover_color
	for paper: ColorRect in papers:
		(paper.material as ShaderMaterial).set_shader_parameter("stain", stain)
	root.show()
	AudioManager.play_ui(&"book_open")
	_turn(0)


func _on_rule_book_opened() -> void:
	var rules: Array[RuleData] = ShiftManager.plan.rules
	var pages: Array[String] = [
		"\n\n[center][font_size=72]RULE BOOK[/font_size]\n\n%d rules tonight.\nRead all of them.\n\n\n[color=#7a1410]They are not the same\nas last night.[/color][/center]" % rules.size()
	]
	for i: int in range(0, rules.size(), RULES_PER_PAGE):
		var blocks: PackedStringArray = []
		for j: int in range(i, mini(i + RULES_PER_PAGE, rules.size())):
			var block: String = "[font_size=44]%d.[/font_size] %s" % [j + 1, rules[j].text]
			if not rules[j].consequence.is_empty():
				block += "\n[color=#7a1410]%s[/color]" % rules[j].consequence
			blocks.append(block)
		pages.append("\n\n".join(blocks))
	_open(pages, RULE_FONT, 34, Color(0.13, 0.04, 0.04), 1.0)


func _on_diary_opened() -> void:
	var pages: Array[String] = [
		"\n\n[center][font_size=56]My diary[/font_size]\n\nNight %d\n\nIf I write it down,\nit happened.[/center]" % Diary.night
	]
	pages.append(_write_chores())
	pages.append_array(Diary.get_pages())
	if pages.size() == 2:
		pages.append("\n\n[center]Nothing yet.\n\nMaybe nothing will.[/center]")
	_open(pages, DIARY_FONT, 23, Color(0.1, 0.13, 0.2), 0.35)


func _write_chores() -> String:
	var list: ChoreList = ChoreList.find(get_tree())
	var lines: PackedStringArray = ["[font_size=40]To do tonight[/font_size]", ""]
	for chore: ChoreData in list.chores:
		if list.is_done(chore.id):
			lines.append("[s]%s[/s]" % chore.title)
		else:
			lines.append("%s  %d/%d\n[color=#5a5148]%s[/color]" % [chore.title, list.get_done(chore.id), list.get_needed(chore.id), chore.hint])
	return "\n".join(lines)
