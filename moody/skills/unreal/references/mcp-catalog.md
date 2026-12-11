# Unreal MCP catalog

Every toolset of Epic's Unreal MCP in Unreal 5.9.0 (++UE5+Release-5.9), captured 2026-12-11 from a live editor: 126 toolsets, 2348 tools. `unreal_mcp` with no engine_id answers `toolsets`, `describe`, and `schema` from the whole catalog, inputs and all; a running editor is needed only to `call` a tool. Made by `selkies-modal-unreal-mcp index`.

## AIAssistantEditor

- `AIAssistantEditor.AIAssistantToolset` (2): These functions help the AI assistant inspect its state as it relates to the larger Unreal Editor.

## AIModuleToolset

- `AIModuleToolset.BehaviorTreeToolset` (25): Inspect and edit BehaviorTree assets in the editor: create trees and blackboards, build,
- `AIModuleToolset.EnvironmentQueryToolset` (14): Inspect and edit Environment Query (EQS) assets in the editor: create a query, add and arrange its

## AgentPluginToolset

- `AgentPluginToolset.AgentPluginToolset` (2): Reads Claude and Codex plugins, skills, and agents from configured directories, plus CLAUDE.md and AGENTS.md from the current working directory.

## AnimBlueprintToolset

- `AnimBlueprintToolset.AnimBlueprintDslToolset` (5): Graph DSL tools for Animation Blueprint assets: AnimGraphs, state machines, and transition rules.

## AnimationAssistantToolset

- `AnimationAssistantToolset.SequencerDirectorToolset` (4): Sequencer Director Blueprint toolset.

## AutomationTestToolset

- `AutomationTestToolset.AutomationTestToolset` (7): Automation test discovery and execution toolset.

## BlueprintToolsets

- `BlueprintToolsets.BlueprintToolset` (97): Provides tools for working with Blueprints: graphs, functions, events, event dispatchers,
- `BlueprintToolsets.BlueprintDslToolset` (7): Graph DSL tools for Blueprint assets, including Level Blueprints, whose path is

## ChaosClothAssetToolset

- `ChaosClothAssetToolset.ChaosClothAssetToolset` (7): Provides tools for creating and assigning ChaosClothAsset clothing data to skeletal meshes.

## CheatsToolset

- `CheatsToolset.CheatsToolset` (2): Provides tools for listing and running cheat commands on the local player, the same commands you

## CommonUIToolset

- `CommonUIToolset.CommonUIToolset` (15): AI debugger for CommonUI activation & focus routing in the current PIE session.

## ConfigSettingsToolset

- `ConfigSettingsToolset.ConfigSettingsToolset` (12): Tools for listing, inspecting, and editing Config Settings sections

## ControlRigEditor

- `ControlRigEditor.ControlRigSequencerEditorLibrary` (238): Helper functions to animate Control Rigs in level sequences from Python, Blueprints, and AI tools.

## CustomizableObjectEditor

- `CustomizableObjectEditor.CustomizableObjectScriptingSubsystem` (78): Creates, edits, inspects and compiles Customizable Objects and their graphs, and creates and edits Macro Libraries.

## DataRegistryToolset

- `DataRegistryToolset.DataRegistryTools` (7): Provides tools for querying and inspecting Data Registries.

## DataflowAgent

- `DataflowAgent.DataflowAgentToolset` (23): Dataflow Agent Toolset - exposes Dataflow graph editing operations as AI agent tools.

## DataflowEditor

- `DataflowEditor.DataflowScriptingSubsystem` (47): Builds, edits and inspects Dataflow graphs (UDataflow), standalone or embedded in an asset (e.g. a cloth asset).

## EaseCurveTool

- `EaseCurveTool.EaseCurveToolSubsystem` (4): Scripting entry points of the Ease Curve Tool. Each acts on the keys selected in the open Sequencer focused on a sequence,

## EditorToolset

- `EditorToolset.ActorToolset` (22): Provides tools for inspecting and modifying actors, including their transforms, labels,
- `EditorToolset.AssetToolset` (24): Generic, type-agnostic operations on project assets: finding and loading them; managing the
- `EditorToolset.CurveAtlasToolset` (13): Creates and edits curve atlas assets and the linear color gradients they contain. An atlas bakes
- `EditorToolset.CurveTableToolset` (10): Creates, imports, and edits CurveTable assets whose rows are simple (non-rich) curves.
- `EditorToolset.DataAssetToolset` (2): Creates and diffs DataAsset assets.
- `EditorToolset.DataTableToolset` (11): Creates, imports, and edits DataTable assets.
- `EditorToolset.EditorAppToolset` (43): Tools for querying and modifying Unreal Editor state: asset imaging,
- `EditorToolset.LevelToolset` (37): Provides tools for working with the currently loaded level, including loading levels, placing,
- `EditorToolset.MaterialInstanceToolset` (14): Creates and modifies MaterialInstanceConstant assets.
- `EditorToolset.MaterialToolset` (25): Creates and edits Material and MaterialFunction assets: their expression graphs, parameter
- `EditorToolset.ObjectToolset` (7): Inspects and modifies the properties of Unreal Objects and Classes, including those defined by
- `EditorToolset.PrimitiveToolset` (4): Provides tools for adding primitive geometry components to actors.
- `EditorToolset.SkeletalMeshToolset` (22): Imports mesh files as SkeletalMesh assets, and inspects and modifies a SkeletalMesh's LODs,
- `EditorToolset.SoundWaveToolset` (2): Imports audio files as SoundWave assets, and exports SoundWave assets to WAV files on disk.
- `EditorToolset.StaticMeshToolset` (22): Imports mesh files as StaticMesh assets, and inspects and modifies StaticMesh LODs,
- `EditorToolset.StringTableToolset` (9): Creates, imports, and edits StringTable assets.
- `EditorToolset.TextureToolset` (4): Imports image files as Texture2D assets, reads texture dimensions and pixel data, and exports
- `EditorToolset.UndoHistoryToolset` (4): Tools for inspecting the Unreal Editor's undo history (the same queue shown in the Undo History
- `EditorToolset.UserDefinedEnumToolset` (8): Creates and edits user-defined enum assets and the enumerators they contain.
- `EditorToolset.UserDefinedStructToolset` (14): Creates and edits user-defined struct assets and the variables they contain.

## Engine

- `Engine.WorldPartitionBlueprintLibrary` (2): World Partition of the editor world for scripts: actor descriptors, actor loading and pinning, world bounds.
- `Engine.ConsoleSubsystem` (5): Drive engine console operations: read and write console variables (CVars), enumerate exec commands, dispatch exec commands.
- `Engine.LogSubsystem` (4): Provides tools for reading the Unreal Engine output log and controlling

## FileSystemToolset

- `FileSystemToolset.FileSystemToolset` (9): Reads and manages files and directories, edits text, and downloads HTTPS resources.

## GASToolsets

- `GASToolsets.GameplayAbilityToolset` (1): Provides tools for creating Gameplay Ability Blueprints.
- `GASToolsets.GameplayCueToolset` (7): Provides tools for inspecting, executing, and managing gameplay cues and their notify assets.
- `GASToolsets.AttributeSetToolset` (2): Provides tools for discovering AttributeSet classes and their gameplay attributes.
- `GASToolsets.AbilitySystemInspectorToolset` (4): Provides tools for inspecting the runtime state of an AbilitySystemComponent.

## GameFeaturesToolset

- `GameFeaturesToolset.GameFeaturesToolset` (14): Provides tools for inspecting Game Feature Plugins, driving them through their lifecycle of

## GameplayTagsToolset

- `GameplayTagsToolset.GameplayTagsToolset` (11): Provides tools for reading and managing gameplay tags in INI tag source files via the project's GameplayTagsManager.

## Graph

- `Graph` (0): "" for the main graph, the sub-graph name otherwise
- `Graph` (0): "UpdateGraph"

## IKRigEditor

- `IKRigEditor.IKRigToolset` (63): AI tools that edit and inspect IK Rig assets: the preview mesh, solvers, goals, bone settings, retarget chains and the retarget root.
- `IKRigEditor.IKRigSolverToolset` (20): AI tools that read and change the settings of an IK Rig's solvers, by the solver's index in the solver stack (see the IK Rig toolset
- `IKRigEditor.IKRetargeterToolset` (89): AI tools that edit and inspect IK Retargeter assets: IK Rigs and preview meshes, the op stack, chain mapping, retarget poses, override sets
- `IKRigEditor.IKRetargetOpToolset` (70): AI tools that read and change the settings of the ops in an IK Retargeter's op stack, by the op's name (see the IK Retargeter toolset
- `IKRigEditor.IKRetargetEvaluationToolset` (13): AI tools that run IK Rigs and IK Retargeters without changing them (retarget a pose or frames of an animation, solve an IK Rig), run a

## InputToolset

- `InputToolset.InputToolset` (2): Presses, holds and releases keys or Enhanced Input actions for the player in a running game (PIE or standalone),

## LevelSequenceEditor

- `LevelSequenceEditor.LevelSequenceEditorBlueprintLibrary` (36): Level Sequence Editor Blueprint Library
- `LevelSequenceEditor.LevelSequenceEditorSubsystem` (145): ULevelSequenceEditorSubsystem

## LiveCodingToolset

- `LiveCodingToolset.LiveCodingToolset` (3): Live Coding compile toolset.

## MVVMToolset

- `MVVMToolset.MVVMToolset` (36): Toolset for authoring ModelViewViewModel (MVVM) data on UMG Widget Blueprints.

## MediaToolset

- `MediaToolset.MediaToolset` (4): Reads images and samples video files. Paths resolve through FileSystemToolset, so native, Unreal virtual-content and plugin paths are all accepted.

## MetaSoundToolset

- `MetaSoundToolset.MetaSoundDiscoveryToolset` (7): What a MetaSound graph can be built from -- node classes, interfaces, data types and pages.
- `MetaSoundToolset.MetaSoundInspectionToolset` (13): What is on a MetaSound builder right now. Read-only.
- `MetaSoundToolset.MetaSoundAuthoringToolset` (24): Create MetaSound builders and edit their graphs.

## NavMeshToolset

- `NavMeshToolset.NavMeshToolset` (21): Answers read-only questions about AI navigation meshes in a live session and the level

## NiagaraToolsets

- `NiagaraToolsets.NiagaraToolset_Info` (1): Niagara Toolset for general Niagara information and guidance.
- `NiagaraToolsets.NiagaraToolset_Component` (4): Niagara Toolset for Niagara Component operations.
- `NiagaraToolsets.NiagaraToolset_Blueprint` (2): Niagara Toolset for Niagara and Blueprint integration.
- `NiagaraToolsets.NiagaraToolset_System` (46): Niagara Toolset for Niagara System operations.
- `NiagaraToolsets.NiagaraToolset_Assets` (4): Niagara Toolset for asset-registry-backed discovery and metadata editing of UNiagaraScript assets.

## Node

- `Node` (0): the node's name, e.g. "CustomizableObjectNodeObject_0", not its title
- `Node` (0): "NodeName" in the main graph, "SubGraphName/NodeName" in a sub-graph; NodeName is the node's name, not its display name
- `Node` (0): "UpdateGraph/NodeName", where NodeName is the node's name, not its display name

## OptimusScripting

- `OptimusScripting.DeformerGraphScriptingSubsystem` (62): Builds, edits, inspects and compiles Deformer Graph assets (UOptimusDeformer).

## PCGEditor

- `PCGEditor.PCGEditorSubsystem` (42): Editor scripting operations for building, inspecting and executing PCG graphs

## PCGToolset

- `PCGToolset.PCGToolset` (32): Toolset for building and modifying PCG graphs
- `PCGToolset.PCGSpatialToolset` (1): PCGSpatial Toolset

## PerfToolset

- `PerfToolset.CsvProfilerToolset` (5): Reads CSV profiler captures (text .csv or compressed .csv.bin) named by a virtual content path, and
- `PerfToolset.MemoryToolset` (1): Memory use of the process this toolset runs in, as the platform reports it. In UEFN that is the editor itself, not the island
- `PerfToolset.StatsToolset` (4): CPU performance telemetry from Unreal's stats system. Provides high-level
- `PerfToolset.GpuProfilerToolset` (1): Per-pass GPU profiler. Captures the GPU work executed in a rendered frame

## PhysicsToolsets

- `PhysicsToolsets.PhysicsAssetToolset` (17): Provides tools for creating and managing Physics Assets.

## Pin

- `Pin` (0): "NodeName.PinName", e.g. "CustomizableObjectNodeObject_0.Components"; the pin's display name is also accepted.
- `Pin` (0): "<NodePath>.PinName", e.g. "StaticMeshImport.Collection"
- `Pin` (0): "UpdateGraph/NodeName.PinName", sub-pins dot-separated, e.g. "UpdateGraph/MyKernel.Primary.Position"

## PluginToolset

- `PluginToolset.PluginToolset` (24): Tools for creating, editing, enabling, and querying Unreal plugins

## RewindDebuggerToolset

- `RewindDebuggerToolset.RewindDebuggerToolset` (12): Rewind Debugger recording inspection toolset.

## RewindDebuggerVLogToolset

- `RewindDebuggerVLogToolset.RewindDebuggerVLogToolset` (1): Rewind Debugger Visual Logger inspection toolset.

## SceneCaptureToolset

- `SceneCaptureToolset.SceneCaptureToolset` (14): Captures what a world or viewport shows, as video or still images: records the Game/PIE viewport or any editor

## SequenceValidator

- `SequenceValidator.SequenceValidatorSubsystem` (2): Script access to the Sequence Validator rules, which check sequences for common authoring mistakes such as

## SequencerAnimTools

- `SequencerAnimTools.SequencerAnimToolsEditorLibrary` (29): Scripting for the Sequencer animation tools: motion trails, Time Posing and the Edit Pivot tool. Python: unreal.SequencerAnimToolsLibrary.

## SequencerScripting

- `SequencerScripting.MovieSceneConditionExtensions` (9): Manages runtime evaluation conditions on movie scene sections, tracks, and track rows.
- `SequencerScripting.MovieSceneEventTrackExtensions` (2): Function library containing methods that should be hoisted onto UMovieSceneEventTrack for scripting
- `SequencerScripting.MovieSceneFolderExtensions` (15): Organizes movie scene folders, their display names, colors and sorting orders, and their child folders, tracks, and object bindings.
- `SequencerScripting.MovieSceneTrackExtensions` (16): Creates, lists, and removes sections owned by movie scene tracks.
- `SequencerScripting.MovieScenePropertyTrackExtensions` (4): Function library containing methods that should be hoisted onto UMovieScenePropertyTrack for scripting
- `SequencerScripting.MovieSceneBindingTagExtensions` (5): Extension methods for reading and writing Sequencer binding tags.
- `SequencerScripting.MovieSceneSectionExtensions` (65): Reads and edits section channels, keys, ranges and evaluation settings. Range frames use the owning movie scene's
- `SequencerScripting.MovieSceneSectionEasingExtensions` (4): Function library containing easing methods that should be hoisted onto UMovieSceneSections for scripting
- `SequencerScripting.MovieSceneSequenceExtensions` (50): Reads and edits sequence tracks, bindings, root folders, frame rates and playback bounds.
- `SequencerScripting.MovieSceneBindingExtensions` (9): Function library containing methods that should be hoisted onto FMovieSceneBindingProxies for scripting
- `SequencerScripting.MovieSceneFloatVectorTrackExtensions` (2): Function library containing methods that should be hoisted onto UMovieSceneFloatVectorTrack for scripting.
- `SequencerScripting.MovieSceneDoubleVectorTrackExtensions` (2): Function library containing methods that should be hoisted onto UMovieSceneDoubleVectorTrack for scripting.
- `SequencerScripting.MovieSceneTimeWarpExtensions` (6): Function library containing methods that relate to time-warp within Sequencer

## SequencerScriptingEditor

- `SequencerScriptingEditor.SequencerToolsFunctionLibrary` (11): This is a set of helper functions to access various parts of the Sequencer API via Python. Because Sequencer itself is not suitable for exposing, most functionality

## SkeletalMeshEditor

- `SkeletalMeshEditor.SkeletalMeshEditorSubsystem` (40): Subsystem for exposing skeletal mesh functionality to scripts.

## SkeletalMeshModelingTools

- `SkeletalMeshModelingTools.SkeletalMeshConversionSubsystem` (1): Python and MCP access to the content browser's Convert to Skeletal Mesh action. Errors raise as "[Code:Argument] Message",

## SlateDebugger

- `SlateDebugger.SlateDebuggerSubsystem` (9): Debugs Slate at runtime. The navigation section records focus changes, navigation attempts

## SlateInspectorToolset

- `SlateInspectorToolset.SlateInspectorToolset` (30): Slate UI automation toolset.

## SourceControl

- `SourceControl.SourceControlHelpers` (42): Editor source control common functionality.

## TemplateSequenceEditor

- `TemplateSequenceEditor.TemplateSequenceEditorSubsystem` (2): Script access to template sequences and camera animation sequences, without needing them open in Sequencer.

## TextureGraphToolset

- `TextureGraphToolset.TextureGraphTools` (18): Tools for creating, inspecting, and editing TextureGraph assets.

## ToolsetRegistry

- `ToolsetRegistry.AgentSkillToolset` (4): Provides tools for listing, reading, and creating/updating skills.

## UMGEditor

- `UMGEditor.UMGDebuggerSubsystem` (6): Debugs UMG at runtime. The widget lifetime log records every user widget constructed,
- `UMGEditor.WidgetBlueprintEditorSubsystem` (47): Creates and edits UMG Widget Blueprints: builds and rearranges the widget tree,

## UnrealEd

- `UnrealEd.EditorActorSubsystem` (1): Actors of the open level's editor world for scripts. The one tool resolves actor descriptors to loaded actors.

## WidgetExecutor

- `WidgetExecutor.WidgetExecutorSubsystem` (24): Acts on live Slate widgets: pointer, keyboard, focus and window actions. The plugin's one entry point for C++, Python

## WidgetFinder

- `WidgetFinder.WidgetFinderSubsystem` (8): Locates live Slate widgets with the Widget Finder query grammar, for agents, C++ and Python.

## WidgetStaticAnalysisToolset

- `WidgetStaticAnalysisToolset.WidgetStaticAnalysisToolset` (5): AI assistant static-analysis tools over UMG widgets: widget tree descriptions, property override

## WorldConditionsToolset

- `WorldConditionsToolset.WorldConditionTools` (2): Inspect WorldCondition (FWorldConditionQueryDefinition, FWorldConditionBase) structs.

## animation_toolset

- `animation_toolset.toolsets.controlrig.ControlRigTools` (44): Tools for creating and editing Control Rig assets, including hierarchy

## conversation_toolset

- `conversation_toolset.toolsets.conversation.ConversationTools` (7): Inspect Conversation Graph (UConversationDatabase) dialogue assets.

## editor_toolset

- `editor_toolset.toolsets.blueprint_diff.BlueprintDiffTools` (3): Compares versions of a Blueprint and writes the changed graphs as HTML that looks like the
- `editor_toolset.toolsets.python_scripting.PythonScriptingTools` (4): Executes arbitrary, unsandboxed Python in the editor with full access to the

## state_tree_toolset

- `state_tree_toolset.state_tree.StateTreeToolset` (49): Inspect and edit StateTree (ST) assets via the existing engine K2 API.
