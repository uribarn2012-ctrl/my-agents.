#pragma once
#include "CoreMinimal.h"
#include "ProceduralMeshComponent.h"
#include "FrostTrails.generated.h"

/** Carved ski tracks left in the snow: two ribbons following the skis, kept across runs. */
UCLASS()
class FROST_API UFrostTrails : public UProceduralMeshComponent
{
	GENERATED_BODY()
public:
	UFrostTrails(const FObjectInitializer& ObjectInitializer);
	/** Side 0/1 = left/right ski. bContact false breaks the ribbon (air). */
	void AddPoint(int32 Side, const FVector& Pos, const FVector& Normal, const FVector& Right, float Depth, bool bContact);
	void Flush();
	void ClearAll();

	UPROPERTY() TObjectPtr<UMaterialInterface> TrailMaterial;
	float Width = 9.f;
	float Spacing = 28.f;
	int32 MaxSections = 160;
	int32 PointsPerSection = 120;

private:
	struct FPt { FVector P, N, R; float Dist; float Depth; };
	struct FStrip { TArray<FPt> Pts; int32 Section = -1; bool bDirty = false; };
	FStrip Cur[2];
	int32 NextSection = 0;
	void Build(FStrip& S);
	void Close(int32 Side);
};
