using UnrealBuildTool;
public class Frost : ModuleRules
{
	public Frost(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "ProceduralMeshComponent", "RenderCore", "Slate", "SlateCore"
		});
	}
}
