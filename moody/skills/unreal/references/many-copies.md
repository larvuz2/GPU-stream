<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Many copies of one thing

A forest, a fence, rubble, grass, a crowd of props. **Never `duplicate_actor` or
`duplicate_actors`, and never a loop that copies an actor**: it can crash the editor and lose what
was not saved. Make one actor that draws every copy as instances of one mesh.

1. `headless_save_all`.
2. Write this to `/tmp/scatter.py`, set the four lines at its top, and run it with
   `selkies-modal-unreal-python /tmp/scatter.py`.
3. `headless_save_all`, then `unreal_editor.picture` of the level.

```python
import math
import random

import unreal

MESH = "/Game/Imported/Tree"  # a static mesh of the project's
LABEL = "Trees"
COUNT = 300
AREA = (-5000.0, -5000.0, 5000.0, 5000.0)  # x and y from and to, in centimeters; z is 0
CLEAR = 600.0  # nothing closer than this to the middle, where the player starts
BATCH = 100

mesh = unreal.load_asset(MESH)
assert isinstance(mesh, unreal.StaticMesh), f"{MESH} is no static mesh"
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for old in actors.get_all_level_actors():
    if old.get_actor_label() == LABEL or old.get_actor_label().startswith(f"{LABEL}_"):
        actors.destroy_actor(old)

random.seed(LABEL)
places = []
while len(places) < COUNT:
    x, y = random.uniform(AREA[0], AREA[2]), random.uniform(AREA[1], AREA[3])
    if math.hypot(x, y) < CLEAR:
        continue
    size = random.uniform(0.8, 1.25)
    turn = unreal.Rotator(roll=0.0, pitch=0.0, yaw=random.uniform(0.0, 360.0))
    places.append(unreal.Transform(unreal.Vector(x, y, 0.0), turn, unreal.Vector(size, size, size)))


def instanced():
    """One actor with every copy as an instance."""
    parts = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    library = unreal.SubobjectDataBlueprintFunctionLibrary
    actor = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(0.0, 0.0, 0.0))
    actor.set_actor_label(LABEL)
    try:
        root = parts.k2_gather_subobject_data_for_instance(actor)[0]
        params = unreal.AddNewSubobjectParams(
            parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent
        )
        handle, reason = parts.add_new_subobject(params)
        data = parts.k2_find_subobject_data_from_handle(handle)
        read = getattr(library, "get_associated_object", None) or library.get_object
        component = read(data)
        assert component is not None, str(reason)
        component.set_static_mesh(mesh)
        for start in range(0, len(places), BATCH):
            component.add_instances(places[start : start + BATCH], False, True)
    except Exception:
        actors.destroy_actor(actor)
        raise


def one_by_one():
    """An actor for each copy, spawned from the mesh, saving between batches."""
    for index, place in enumerate(places):
        actor = actors.spawn_actor_from_object(mesh, place.translation, place.rotation.rotator())
        actor.set_actor_label(f"{LABEL}_{index:04d}")
        actor.set_actor_scale3d(place.scale3d)
        if index % BATCH == BATCH - 1:
            unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)


try:
    instanced()
    print(f"{LABEL}: {COUNT} instances of {MESH} in one actor")
except Exception as error:
    print(f"instancing failed ({error}); spawning each from the mesh")
    one_by_one()
    print(f"{LABEL}: {COUNT} actors")
```

For the player to walk through grass and flowers, turn their mesh's collision off; trunks and rocks
keep it.
