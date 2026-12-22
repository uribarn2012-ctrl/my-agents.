#pragma once
#include "CoreMinimal.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "FrostSpray.generated.h"

/** CPU snow-spray particles drawn as camera-facing instanced quads (soft translucent puffs). */
UCLASS()
class FROST_API UFrostSpray : public UInstancedStaticMeshComponent
{
	GENERATED_BODY()
public:
	UFrostSpray();
	void Emit(const FVector& Pos, const FVector& Vel, float Size0, float Size1, float Life, float Alpha);
	void Simulate(float Dt, const FVector& CamLoc, const FQuat& CamRot);
	void ClearParticles() { Parts.Reset(); }

	int32 MaxParticles = 1000;
	float Gravity = -520.f;   // cm/s^2 (snow dust floats)
	float Drag = 2.2f;        // 1/s

private:
	struct FPart { FVector P, V; float Age, Life, S0, S1, Rot, RotV, A; };
	TArray<FPart> Parts;
	TArray<FTransform> Xf;
	bool bPool = false;
};
