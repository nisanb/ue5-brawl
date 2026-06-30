// Copyright BrawlArena. All Rights Reserved.

using UnrealBuildTool;
using System.Collections.Generic;

public class BrawlArenaEditorTarget : TargetRules
{
	public BrawlArenaEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		// V7 matches UE 5.8's current defaults for all warning/conformance settings,
		// which is required for installed-engine projects sharing UnrealEditor build products.
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("BrawlArena");
	}
}
