# Character sheets for testing

Each file here is one character, written in a simple YAML format, so the app's costs can
be checked against real characters. If you'd like to contribute, copy one of the files,
change it to match your character, and send it in. Don't worry about getting every
name right: the checker says what it doesn't recognise and suggests the right name.

Check a file (or the whole folder) with:

```sh
python -m tl_character_creator.sheets tests/characters/kelvor.yaml   # -v shows every line
```

It prints every line whose cost differs from the app's price (and whether the sheet
explains why), and any line it can't read. A difference isn't necessarily a mistake on
the sheet: costs change over time, and some differences are bugs in the app.

## The format

```yaml
# Anything after a # is a comment.
name: Kelvor
source: Kelvor's own sheet, summer 2026      # where it came from
race: Elf
class: Warrior                # a multi-class is written "Warrior/Scout"
guild: Guards                 # leave out if none
guild_rank: 12                # optional
guild_subtype: Tree           # only for guilds with subtypes (Druids)
guild_choices:                # only for guild bonuses that involve a choice
  pathfinder_weapon_chain: Dagger
cp: 551                       # total CP earned (Rank x 10)
ranks: [Corporal]             # Defender titles gained, in order (their bonus CP come with them)
bonus_cp: 5                   # other extra CP that don't count for Rank (e.g. Destiny)
schools: [Fire, [Earth, Air], Light]   # school order, primary first; [..] = learnt together
path: Justice                 # a Priest's Path; for Nature, also give the Sects:
sects: [Animal, Tree]         # Sect order, primary first
notes: |
  Anything else worth knowing.

skills:
  - Dexterity 1 to 4: 60
  - Dagger Proficiency to Mastery: 30
  - Ambidexterity: 5

spells:
  Fire:
    - Ignite: 6
    - Fire Dart 2: 12

miracles:
  Order:
    - Heal Wounds 4: 4

companion:                    # a Barbarian's Fetch / Spirit Guide improvements
  - Toughness 3: 27           # the new level; points for Life / Mana / Standing;
  - Spells 0: 2               # a new spell slot's level

other:                        # anything the app can't price yet
  - Hero ability, Iron Will: ~

items:                        # what the character owns, written as in a save file
  - {kind: weapon, weapon: 2H Spear, quality: Superior}
```

## Writing purchase lines

Each line is `- <what you bought>: <the cost on your sheet>`.

| Line | Means |
| --- | --- |
| `- Ambidexterity: 5` | one purchase |
| `- Recognise Creature Specialisation: 1` | one step of a chain |
| `- Dagger Proficiency to Mastery: 30` | every step from Proficiency to Mastery, 30 CP in total |
| `- Dexterity 1 to 4: 60` | levels 1 to 4 |
| `- Dexterity 3: 36` | level 3 only |
| `- Enhance Life 1 to 33: 45` | the first 33 points of Life |
| `- Magic Ritual (Fire) 0 to 2: 27` | brackets give the school / Path / Sect for rituals, ceremonies, Enchant Item and Consecrate Item |
| `- 1H Weapon (Sharp) Proficiency: 5` | brackets on a weapon skill give the weapon type: Sharp, Blunt or Polearm for 1H and 2H Weapon and Throwing (or the full type, `1H Sharp`); other weapon chains have only one type |
| `- Subdue Proficiency (1H Blunt): 3` | Subdue's weapon type |
| `- Favoured Weapon (Uklor's Revenge, 1H Blunt): 12` | Favoured / Chosen Weapon: the particular weapon and its type (the type is needed for the price) |
| `- Chain (layer 2) Proficiency: 1` | an armour skill's layer; a second line for the same armour step is its second layer anyway. Other bracket text is just a note |
| `- Enhanced Combination (Furs/Leather & Chain): 9` | the two armours combined |
| `- Weapon Adept 3 (Through, 2H Polearm): 15` | an Adept: its level, then the ability and the weapon type (Weapon Adept) or one of your own spell / miracle chains (`Magic Adept 2 (Self to Touch, Fire Dart)`) |
| `- Background Skills (Climbing): 5` | which background skill |
| `- Read/Write School Runes (Earth): 3` | which school or Path |
| `- Create Trap 2 (Spike Trap 15): 6` | a trap: its level, then which trap |
| `- Multicast (Fire Dart 6 + Ignite): 30` | the castings combined, which must be in your spells |

- **Spells and miracles** go under the name of their list (`Fire:`, `Order:`,
  `Tree:` ...), one line per spell or miracle, using the names in the casting tables.
- **The cost** is what your sheet says. Use `~` if you don't know it.
- **Notes and free skills:** `- Chain Proficiency: {cost: 0, free: guild, note: "Guards'
  free proficiency"}`. A free skill was given to you, so it isn't priced: `free: guild`
  for one of your guild's (or OutKingdom class's) free skills, `free: background` for a
  free background skill level, `free: true` for anything else.
- **Known differences:** once a difference is understood, say why on the line:
  `- Double Strength: {cost: 60, differs: "an old cost"}`. The tests fail on any
  difference without a reason, and on a reason the app no longer needs.
- **Skill names** are the ones in the race skill tables (`1H Weapon`, `Furs/Leather`,
  `Recognise Creature`, `Toughness` ...). Write steps in full (`Specialisation`, not
  `Spec`).
- Write a line twice if you bought the skill twice (e.g. two layers of armour).
