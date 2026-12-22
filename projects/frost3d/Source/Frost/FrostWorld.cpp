#include "FrostWorld.h"
#include "FrostTrack.h"
#include "FrostTrackData.h"
#include "Components/StaticMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"

static UStaticMesh* FrostLoadMesh(const FString& Name)
{
	return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Frost/Meshes/%s.%s"), *Name, *Name));
}

AFrostWorld::AFrostWorld()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);

	for (int32 i = 0; i < FrostData::NumTerrainTiles; ++i)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Terrain_%d"), i));
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Static);
		Terrain.Add(C);
	}
	for (int32 i = 0; i < 3; ++i)
	{
		UHierarchicalInstancedStaticMeshComponent* C = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(*FString::Printf(TEXT("Trees_%d"), i));
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Static);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Trees.Add(C);
	}
	for (int32 i = 0; i < 4; ++i)
	{
		UHierarchicalInstancedStaticMeshComponent* C = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(*FString::Printf(TEXT("Rocks_%d"), i));
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Static);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Rocks.Add(C);
	}
	Markers = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Markers"));
	Markers->SetupAttachment(RootComponent);
	Markers->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Nets = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Nets"));
	Nets->SetupAttachment(RootComponent);
	Nets->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	StartArch = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StartArch"));
	StartArch->SetupAttachment(RootComponent);
	StartArch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FinishArch = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FinishArch"));
	FinishArch->SetupAttachment(RootComponent);
	FinishArch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void AFrostWorld::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Rebuild();
}

void AFrostWorld::BeginPlay()
{
	Super::BeginPlay();
	if (Trees.Num() && Trees[0]->GetInstanceCount() == 0)
	{
		Rebuild();
	}
}

void AFrostWorld::Rebuild()
{
	SetActorTransform(FTransform::Identity);
	for (int32 i = 0; i < Terrain.Num(); ++i)
	{
		const FString Name = FrostData::TerrainTiles[i];
		Terrain[i]->SetStaticMesh(FrostLoadMesh(Name));
		const bool bDetail = Name.Contains(TEXT("_D_"));
		Terrain[i]->SetCollisionProfileName(bDetail ? TEXT("BlockAll") : TEXT("NoCollision"));
		Terrain[i]->bUseAsOccluder = true;
	}

	TArray<TArray<FTransform>> TreeX; TreeX.SetNum(Trees.Num());
	for (int32 i = 0; i < FrostData::NumTrees; ++i)
	{
		const FrostData::FTreeP& T = FrostData::Trees[i];
		const int32 V = FMath::Clamp(T.V, 0, Trees.Num() - 1);
		TreeX[V].Add(FTransform(FRotator(0, T.Yaw, 0), FVector(T.X, T.Y, T.Z), FVector(T.Scale)));
	}
	for (int32 v = 0; v < Trees.Num(); ++v)
	{
		Trees[v]->ClearInstances();
		Trees[v]->SetStaticMesh(FrostLoadMesh(FString::Printf(TEXT("SM_Spruce_%d"), v)));
		Trees[v]->AddInstances(TreeX[v], false, true);
	}

	TArray<TArray<FTransform>> RockX; RockX.SetNum(Rocks.Num());
	for (int32 i = 0; i < FrostData::NumRocks; ++i)
	{
		const FrostData::FRockP& R = FrostData::Rocks[i];
		const int32 V = FMath::Clamp(R.V, 0, Rocks.Num() - 1);
		RockX[V].Add(FTransform(FRotator(R.Pitch, R.Yaw, R.Roll), FVector(R.X, R.Y, R.Z), FVector(R.Scale)));
	}
	for (int32 v = 0; v < Rocks.Num(); ++v)
	{
		Rocks[v]->ClearInstances();
		Rocks[v]->SetStaticMesh(FrostLoadMesh(FString::Printf(TEXT("SM_Rock_%d"), v)));
		Rocks[v]->AddInstances(RockX[v], false, true);
	}

	Markers->ClearInstances();
	Markers->SetStaticMesh(FrostLoadMesh(TEXT("SM_Marker")));
	for (int32 i = 0; i < FrostData::NumMarkers; ++i)
	{
		const FrostData::FPropP& M = FrostData::Markers[i];
		Markers->AddInstance(FTransform(FRotator(0, M.Yaw, 0), FVector(M.X, M.Y, M.Z)), true);
	}
	Nets->ClearInstances();
	Nets->SetStaticMesh(FrostLoadMesh(TEXT("SM_Net")));
	for (int32 i = 0; i < FrostData::NumNets; ++i)
	{
		const FrostData::FPropP& N = FrostData::Nets[i];
		Nets->AddInstance(FTransform(FRotator(0, N.Yaw + 90.f, 0), FVector(N.X, N.Y, N.Z)), true);
	}

	UStaticMesh* Arch = FrostLoadMesh(TEXT("SM_Arch"));
	auto PlaceArch = [&](UStaticMeshComponent* C, float S)
	{
		C->SetStaticMesh(Arch);
		const FVector P = FrostTrack::Point(S);
		const float H = FMath::RadiansToDegrees(FrostTrack::HeadingAt(S));
		const float W = FrostTrack::HalfWidthAt(S) / 900.f;   // the arch mesh spans +-9 m
		C->SetWorldTransform(FTransform(FRotator(0, H + 90.f, 0), P, FVector(FMath::Max(W, 1.f), 1.f, 1.f)));
	};
	PlaceArch(StartArch, 400.f);
	PlaceArch(FinishArch, FrostTrack::FinishS());
	StartArch->SetMaterialByName(TEXT("Banner"), LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Frost/Materials/MI_BannerStart.MI_BannerStart")));
}
