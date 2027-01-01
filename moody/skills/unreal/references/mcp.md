# Unreal MCP: the editor's own tools, beside Moody's

The open editor answers two ways, and they complement each other:

- **Moody's Unreal tools**: `selkies-modal-unreal-tool` and `selkies-modal-unreal-render`, run with
  `engine_exec`. Each is a finished job that hands back something the person looks at: a contact
  sheet, a turntable, a shot, a flythrough, a 4K still, looks, a playtest video with a verdict, a
  health report. One call does what would take dozens of editor operations, the same way every
  time, and it keeps the team's own assets untouched.
- **Unreal MCP**: `unreal_mcp`. These are Epic's live tools in the same editor, about a hundred
  toolsets with one small operation per call. Use them to look at anything in the project and to
  make exact edits: an actor's transform, a material parameter, a Blueprint node, a camera key, a
  log entry, a console command.

**The rule.** Inspect and edit with MCP. Produce and show with Moody's tools. When a request ends in
something the person looks at, it ends with a Moody tool. A question about the project, or an exact
change, goes through MCP. Never rebuild a turntable or a shot from fifty MCP calls: `turntable` and
`shot` do it in one.

**On Builder, the machine without the editor's picture**, the same MCP server answers on the same
project, with Moody's scene tools beside Epic's (`headless_inspect_scene`, `headless_upsert_actor`,
`headless_apply_scene`, `headless_import_asset`, `headless_save_all`, and the rest; the skill lists
them). Moody's picture tools answer `needs: editor` there, so a request that ends in a picture ends
with `unreal_editor.picture` or the published game instead. Epic's toolsets that capture or show the view
(`SceneCaptureToolset`), act on the editor's windows (`WidgetExecutor`, Slate), or play in the
editor need the Unreal Editor; the rest work. Save with `headless_save_all`.

## Calling it

Steps 1 to 3 need no engine. Without `engine_id` they answer at once from the catalog of every
tool and its inputs ([mcp-catalog.md](mcp-catalog.md) lists the toolsets by module), so look tools
up before the editor is even open. Give `engine_id` only to read a running editor's own list, where the project's
plugins add toolsets, and to call.

1. `unreal_mcp(action="toolsets", match="sequence keys")`: the toolsets whose name or description
   holds those words, one line each. Leave `match` out to list all of them, which is long.
2. `action="describe", names=["EditorToolset.ActorToolset"]`: that toolset's tools, each marked
   `(read)`, `(write)`, or `(execute)`. A name the catalog lacks comes back under `not_found`, with
   the closest names it has.
3. `action="schema", names=["EditorToolset.ActorToolset.GetActorTransform"]`: a tool's inputs.
   Never guess an input's name; read it here first.
4. `unreal_mcp(engine_id, action="call", tool="EditorToolset.ActorToolset.GetActorTransform",
   arguments={...})`: runs it in the open editor. The answer is in `structured.returnValue`.

**Arguments.** An object (an asset, an actor, a sequence, a section) is written
`{"refPath": "/Game/Path/Asset.Asset"}`. A handle that one call returns, such as a binding, a
channel, or a key, is passed back to the next call exactly as it came. Narrow every search
(`maxResults`, `name`, `folderPath`). A long answer is cut, and the whole of it is saved at
`full_text`, which you can read with `engine_exec` if you need more. A picture a tool returns is
saved under `renders/mcp/`: show it with `preview`, and never ask for it as text.

**When it fails.** A refusal in the editor's own words means the arguments did not match the
schema, or the object does not exist: read the schema and call again. A call waits on its own
for an editor that is still opening; "not answering" after that says what the editor is doing, or
that no project is open, which `unreal_project.open` fixes. Calls run one at a time on the editor's game
thread, so don't fire many at once.

## What to reach for

These toolset names were checked on this machine's Unreal 5.9.

| Need | Toolset (useful tools) |
|---|---|
| Find assets, what uses what, check, save | `EditorToolset.AssetToolset` (`FindAssets`, `GetReferencers`, `GetDependencies`, `ValidateAssets`, `IsDirty`, `SaveAsset`, `Duplicate`, `Move`) |
| The open level and its actors | `EditorToolset.LevelToolset` (`GetCurrentLevel`, `LoadLevel`, `FindActors`, `AddToSceneFromAsset`, `TraceWorld`, `SaveActor`) |
| One actor | `EditorToolset.ActorToolset` (`GetActorTransform`, `SetActorTransform`, `GetComponents`, `GetActorBounds`, `GetCanonicalActorState`, `LookAt`) |
| Any property of an object | `EditorToolset.ObjectToolset` |
| Materials | `EditorToolset.MaterialToolset`, `EditorToolset.MaterialInstanceToolset` |
| Meshes, textures, sounds | `EditorToolset.StaticMeshToolset`, `EditorToolset.SkeletalMeshToolset`, `EditorToolset.TextureToolset`, `EditorToolset.SoundWaveToolset` |
| Tables and data | `EditorToolset.DataTableToolset`, `EditorToolset.CurveTableToolset`, `EditorToolset.StringTableToolset`, `EditorToolset.DataAssetToolset` |
| Blueprints | `BlueprintToolsets.BlueprintToolset`, `BlueprintToolsets.BlueprintDslToolset`, `editor_toolset.toolsets.blueprint_diff.BlueprintDiffTools` |
| Sequences | `SequencerScripting.MovieSceneSequenceExtensions` (bindings, tracks, playback range), `...MovieSceneBindingExtensions`, `...MovieSceneTrackExtensions` (sections), `...MovieSceneSectionExtensions` (channels and keys: `GetNumericChannels`, `GetKeys`, `GetDoubleKeyValue`, `SetDoubleKeyValue`, `AddDoubleKey`, `SetRange`); the Sequencer that is open: `LevelSequenceEditor.LevelSequenceEditorSubsystem`; checks: `SequenceValidator.SequenceValidatorSubsystem` |
| Rigs and animation | `ControlRigEditor.ControlRigSequencerEditorLibrary`, `animation_toolset.toolsets.controlrig.ControlRigTools`, `AnimationAssistantToolset.SequencerDirectorToolset`, `AnimBlueprintToolset.AnimBlueprintDslToolset`, `IKRigEditor.*` (IK rigs and retargeting), `SkeletalMeshEditor.SkeletalMeshEditorSubsystem` |
| Effects, procedural content, sound | `NiagaraToolsets.*`, `PCGToolset.*`, `MetaSoundToolset.*`, `DataflowEditor.DataflowScriptingSubsystem` |
| Interface | `UMGEditor.WidgetBlueprintEditorSubsystem`, `MVVMToolset.MVVMToolset`, `WidgetExecutor.WidgetExecutorSubsystem` (acts on the live interface: pointer, keyboard, focus), `CommonUIToolset.CommonUIToolset` |
| Gameplay | `GameplayTagsToolset`, `GASToolsets.*`, `AIModuleToolset.BehaviorTreeToolset`, `state_tree_toolset.state_tree.StateTreeToolset`, `NavMeshToolset`, `PhysicsToolsets.PhysicsAssetToolset`, `InputToolset`, `CheatsToolset` |
| Why something fails, how fast it runs | `Engine.LogSubsystem` (`GetLogEntries`), `Engine.ConsoleSubsystem`, `AutomationTestToolset`, `PerfToolset.StatsToolset`, `PerfToolset.GpuProfilerToolset`, `PerfToolset.CsvProfilerToolset`, `PerfToolset.MemoryToolset` |
| A picture of the editor now (the Unreal Editor only) | `SceneCaptureToolset.SceneCaptureToolset` (`CaptureActiveEditorView`, `CaptureEditorViewport`, `Capture`) |
| The project itself | `ConfigSettingsToolset`, `PluginToolset`, `SourceControl.SourceControlHelpers`, `LiveCodingToolset` |
| Undo | `EditorToolset.UndoHistoryToolset` |
| Epic's own guidance | `ToolsetRegistry.AgentSkillToolset` (`ListSkills`, `GetSkills`). Read the matching one before a large edit in an area you have not worked in yet: Blueprint graphs, Niagara, PCG. |

## How they work together

- **Change a shot, then show it.**
  1. MCP walks the sequence down to the key:
     - `GetBindings` on the sequence;
     - `GetDisplayName` on each binding, to find the one called "Cine Camera Actor";
     - `GetTracks` on that binding, then the transform track's `GetSections`;
     - `GetNumericChannels`, which names channels such as `Location.Z` and `Rotation.Z`;
     - `GetKeys`, then `GetDoubleKeyValue` and `SetDoubleKeyValue` (centimeters, degrees).
  2. Save it: `EditorToolset.AssetToolset.SaveAsset`.
  3. Render only the frames that changed: `selkies-modal-unreal-render SEQUENCE --from F --to L`.
     24 frames took 3 to 7 s. Show the clip.

  The same walk retimes a section (`SetRange`), and the shot's own tool remakes the move (`shot`).
- **Fix gameplay and prove it.** `playtest` returns a verdict, the errors the editor logged, and a
  video. Inspect the failing Blueprint with the Blueprint toolset and fix it (compile it there).
  Then run `playtest` again with the same `--at` and `--console` scenario, and compare the two
  verdicts.
- **Look development.** Set a parameter with `MaterialInstanceToolset`, then show it with a
  `turntable` or a `still`.
- **Questions about the project.**
  - "What uses this material?": `GetReferencers`.
  - "What is in this level?": `FindActors`. Summarize the answer; never paste it.
  - "Why does it fail?": `GetLogEntries`, then `health`.
- **A render that came out black.** The render says so (`warning`): the open level has no light.
  Find a lit level with `FindAssets` (`assetType` `/Script/Engine.World` under `/Game`), and open
  it with `LoadLevel`, or add a light. Then render again.
- **Placing something.** Use `AddToSceneFromAsset` and `SetActorTransform`, then show it with a
  `still` or a `shot` at the player start.

## Rules

- **Reads are free.** A write changes the team's project:
  - Do one the person asked for, and say what you changed.
  - Ask before an edit they did not ask for (`ask_user`).
  - Never delete their assets, and never rewrite their levels to show something; show it with
    Moody's tools under `/Game/Moody`.
- **Save what you change.** A write lives in the engine until it is saved (`SaveAsset`,
  `SaveActor`, or `headless_save_all` for everything). The machine also saves everything as it stops.
- **Prefer a dedicated tool.** `PythonScriptingTools` and `Engine.ConsoleSubsystem` can do
  anything; use them only when no dedicated tool does the job.
- **A Python script never blocks the editor.** `execute_python` refuses `time.sleep`; wait with
  `await asyncio.sleep(...)`, which a script may use at its top level.
- **Use the one-call job when one exists.** Use MCP for what Moody's tools don't do, and Moody's
  tools for what MCP would take many calls to do.
