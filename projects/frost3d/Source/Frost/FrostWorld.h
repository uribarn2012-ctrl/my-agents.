#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FrostWorld.generated.h"

class UStaticMeshComponent; class UHierarchicalInstancedStaticMeshComponent; class UInstancedStaticMeshComponent;

/** Places the generated mountain: terrain tiles, forest, rocks, gates, safety nets and arches (data from FrostTrackData.h). */
UCLASS()
class FROST_API AFrostWorld : public AActor
{
	GENERATED_BODY()
public:
	AFrostWorld();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	UFUNCTION(CallInEditor, Category = "Frost") void Rebuild();

protected:
	UPROPERTY(VisibleAnywhere, Category = "Frost") TArray<TObjectPtr<UStaticMeshComponent>> Terrain;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Trees;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Rocks;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UInstancedStaticMeshComponent> Markers;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UInstancedStaticMeshComponent> Nets;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> StartArch;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> FinishArch;
};
