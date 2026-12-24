#include "FrostSkier.h"
#include "FrostTrack.h"
#include "FrostTrackData.h"
#include "FrostAnimInstance.h"
#include "FrostSpray.h"
#include "FrostTrails.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "InputKeyEventArgs.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "HAL/PlatformMisc.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogFrost, Log, All);

namespace
{
	constexpr float G = 981.f;
	constexpr float Step = 1.f / 240.f;
	float Damp(float Rate, float Dt) { return 1.f - FMath::Exp(-Rate * Dt); }
	UStaticMesh* GearMesh(const TCHAR* Name)
	{
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Frost/Meshes/%s.%s"), Name, Name));
	}
	template <class T> T* Asset(const TCHAR* Path) { return LoadObject<T>(nullptr, Path); }
}

AFrostSkier::AFrostSkier()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	AutoPossessPlayer = EAutoReceiveInput::Player0;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Visual = CreateDefaultSubobject<USceneComponent>(TEXT("Visual"));
	Visual->SetupAttachment(Root);
	Visual->SetUsingAbsoluteRotation(true);

	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Visual);
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Manny(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (Manny.Succeeded()) Body->SetSkeletalMeshAsset(Manny.Object);
	Body->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	Body->SetAnimInstanceClass(UFrostAnimInstance::StaticClass());
	Body->SetGenerateOverlapEvents(false);

	auto MakeGear = [this](const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(Parent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		return C;
	};
	SkiL = MakeGear(TEXT("SkiL"), Visual);
	SkiR = MakeGear(TEXT("SkiR"), Visual);
	BootL = MakeGear(TEXT("BootL"), Body);
	BootR = MakeGear(TEXT("BootR"), Body);
	Helmet = MakeGear(TEXT("Helmet"), Body);
	Goggles = MakeGear(TEXT("Goggles"), Body);
	PoleL = MakeGear(TEXT("PoleL"), Visual);
	PoleR = MakeGear(TEXT("PoleR"), Visual);

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Root);
	Camera->SetUsingAbsoluteLocation(true);
	Camera->SetUsingAbsoluteRotation(true);
	Camera->bConstrainAspectRatio = false;
	Camera->SetFieldOfView(82.f);

	WindAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("WindAudio"));
	WindAudio->SetupAttachment(Root);
	WindAudio->bAutoActivate = false;
	CarveAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("CarveAudio"));
	CarveAudio->SetupAttachment(Root);
	CarveAudio->bAutoActivate = false;

	Spray = CreateDefaultSubobject<UFrostSpray>(TEXT("Spray"));
	Spray->SetupAttachment(Root);
	Trails = CreateDefaultSubobject<UFrostTrails>(TEXT("Trails"));
	Trails->SetupAttachment(Root);
}

void AFrostSkier::BeginPlay()
{
	Super::BeginPlay();
	const TCHAR* Cmd = FCommandLine::Get();
	bAutoPilot = FParse::Param(Cmd, TEXT("frostauto"));
	bKeyTest = !bAutoPilot && FParse::Param(Cmd, TEXT("frostkeys"));
	FString Shots;
	if (FParse::Value(Cmd, TEXT("frostshots="), Shots, false))
	{
		TArray<FString> Parts;
		Shots.Replace(TEXT(";"), TEXT(",")).Replace(TEXT("+"), TEXT(",")).ParseIntoArray(Parts, TEXT(","));
		for (const FString& P : Parts) ShotTimes.Add(FCString::Atof(*P));
	}
	else if (bAutoPilot)
	{
		ShotTimes = { 1.0f, 3.5f, 6.f, 8.5f, 11.f, 13.5f, 16.f, 18.5f, 21.f, 24.f };
	}

	Body->SetMaterialByName(TEXT("M_HeadLegs"), Asset<UMaterialInterface>(TEXT("/Game/Frost/Materials/M_OutfitLegs.M_OutfitLegs")));
	Body->SetMaterialByName(TEXT("M_Torso"), Asset<UMaterialInterface>(TEXT("/Game/Frost/Materials/M_OutfitTorso.M_OutfitTorso")));
	Poser.Init(Body->GetSkeletalMeshAsset());
	AttachGear();
	BodyRel = Body->GetRelativeTransform();

	if (USoundBase* W = Asset<USoundBase>(TEXT("/Game/Frost/Audio/S_Wind.S_Wind"))) { WindAudio->SetSound(W); WindAudio->SetVolumeMultiplier(0.f); WindAudio->Play(); }
	if (USoundBase* C = Asset<USoundBase>(TEXT("/Game/Frost/Audio/S_Carve.S_Carve"))) { CarveAudio->SetSound(C); CarveAudio->SetVolumeMultiplier(0.f); CarveAudio->Play(); }
	LandSound = Asset<USoundBase>(TEXT("/Game/Frost/Audio/S_Land.S_Land"));
	CrashSound = Asset<USoundBase>(TEXT("/Game/Frost/Audio/S_Crash.S_Crash"));
	FinishSound = Asset<USoundBase>(TEXT("/Game/Frost/Audio/S_Finish.S_Finish"));

	Spray->SetStaticMesh(GearMesh(TEXT("SM_SprayQuad")));
	Spray->SetMaterial(0, Asset<UMaterialInterface>(TEXT("/Game/Frost/Materials/M_Spray.M_Spray")));
	Trails->TrailMaterial = Asset<UMaterialInterface>(TEXT("/Game/Frost/Materials/M_Track.M_Track"));
	Body->PrimaryComponentTick.AddPrerequisite(this, PrimaryActorTick);
	ResetRun();
}

void AFrostSkier::AttachGear()
{
	SkiL->SetStaticMesh(GearMesh(TEXT("SM_Ski"))); SkiR->SetStaticMesh(GearMesh(TEXT("SM_Ski")));
	BootL->SetStaticMesh(GearMesh(TEXT("SM_Boot"))); BootR->SetStaticMesh(GearMesh(TEXT("SM_Boot")));
	Helmet->SetStaticMesh(GearMesh(TEXT("SM_Helmet")));
	Goggles->SetStaticMesh(GearMesh(TEXT("SM_Goggles")));
	PoleL->SetStaticMesh(GearMesh(TEXT("SM_Pole"))); PoleR->SetStaticMesh(GearMesh(TEXT("SM_Pole")));
	SkiL->AttachToComponent(Visual, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	SkiR->AttachToComponent(Visual, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	PoleL->AttachToComponent(Visual, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	PoleR->AttachToComponent(Visual, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	SkiL->SetRelativeLocation(FVector(7.5f, -15.f, 0.f));
	SkiR->SetRelativeLocation(FVector(7.5f, 15.f, 0.f));
	if (!Poser.IsValid()) return;
	const TArray<FTransform>& Ref = Poser.GetRefComponentPose();
	auto AttachTo = [&](UStaticMeshComponent* C, int32 Bone, const FTransform& DesiredCS)
	{
		if (Bone == INDEX_NONE) return;
		C->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Body->GetBoneName(Bone));
		C->SetRelativeTransform(DesiredCS.GetRelativeTransform(Ref[Bone]));
	};
	const FRotator Face(0.f, 90.f, 0.f);   // gear +X (toe / face) -> mesh +Y (forward)
	const FVector FL = Ref[Poser.FootL].GetLocation(), FR = Ref[Poser.FootR].GetLocation();
	AttachTo(BootL, Poser.FootL, FTransform(Face, FVector(FL.X, FL.Y + 5.f, -1.5f), FVector(1.0f, 0.95f, 0.76f)));
	AttachTo(BootR, Poser.FootR, FTransform(Face, FVector(FR.X, FR.Y + 5.f, -1.5f), FVector(1.0f, 0.95f, 0.76f)));
	AttachTo(Helmet, Poser.Head, FTransform(Face, FVector(0.f, 1.5f, 172.f)));
	AttachTo(Goggles, Poser.Head, FTransform(Face, FVector(0.f, 1.5f, 170.3f)));
}

float AFrostSkier::GetProgress() const
{
	return FMath::Clamp((BestS - 700.f) / (FrostTrack::FinishS() - 700.f), 0.f, 1.f);
}

void AFrostSkier::ResetRun()
{
	if (Body->IsSimulatingPhysics())
	{
		Body->SetSimulatePhysics(false);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->AttachToComponent(Visual, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		Body->SetRelativeTransform(BodyRel);
		AttachGear();
	}
	const float S0 = 700.f;
	Pos = FrostTrack::Point(S0);
	float Gz; FVector Gn;
	if (TraceGround(Pos, Gz, Gn)) { Pos.Z = Gz; GroundN = Gn; }
	Yaw = FrostTrack::HeadingAt(S0);
	Vel = FVector::ZeroVector;
	Lean = YawRate = Skid = Incline = AirTime = LandSquash = LandSquashV = SkidYaw = LeadFoot = 0.f;
	bAir = bOffPiste = false;
	RunState = EFrostRun::Ready; RunTime = StateTime = 0.f; bNewBest = false; Message.Reset();
	BestS = TrackS = S0; TrackD = 0.f; Accum = 0.f;
	VisN = GroundN;
	SetActorLocation(Pos);
	Spray->ClearParticles();
	Trails->AddPoint(0, Pos, GroundN, FVector::RightVector, 0.f, false);
	Trails->AddPoint(1, Pos, GroundN, FVector::RightVector, 0.f, false);
	bCamInit = false; CamOrbit = 0.f;
}

bool AFrostSkier::TraceGround(const FVector& At, float& OutZ, FVector& OutN) const
{
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(FrostGround), true, this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 250.f), At - FVector(0, 0, 600.f), ECC_WorldStatic, Q))
	{
		OutZ = Hit.ImpactPoint.Z;
		OutN = Hit.ImpactNormal;
		return true;
	}
	return false;
}

void AFrostSkier::ReadInput(float Dt)
{
	InSteer = InTuck = InBrake = 0.f;
	bInPop = bInStart = bInRestart = false;
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;
	auto Down = [PC](const FKey& K) { return PC->IsInputKeyDown(K); };
	auto Pressed = [PC](const FKey& K) { return PC->WasInputKeyJustPressed(K); };
	float S = 0.f;
	if (Down(EKeys::A) || Down(EKeys::Left)) S -= 1.f;
	if (Down(EKeys::D) || Down(EKeys::Right)) S += 1.f;
	S += PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
	InTuck = (Down(EKeys::W) || Down(EKeys::Up)) ? 1.f : PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis);
	InBrake = (Down(EKeys::S) || Down(EKeys::Down)) ? 1.f : PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);
	bInPop = Pressed(EKeys::SpaceBar) || Pressed(EKeys::Gamepad_FaceButton_Bottom);
	bInRestart = Pressed(EKeys::R) || Pressed(EKeys::Gamepad_Special_Right);
	if (Pressed(EKeys::Escape))
	{
		UE_LOG(LogFrost, Display, TEXT("FROST quit"));
		UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, false);
	}
	bool bTouch = false;
	int32 VX = 1, VY = 1;
	PC->GetViewportSize(VX, VY);
	for (ETouchIndex::Type T : { ETouchIndex::Touch1, ETouchIndex::Touch2 })
	{
		float X, Y; bool bP = false;
		PC->GetInputTouchState(T, X, Y, bP);
		if (!bP) continue;
		bTouch = true;
		const float U = X / FMath::Max(VX, 1);
		if (U < 0.4f) S -= 1.f; else if (U > 0.6f) S += 1.f; else InBrake = 1.f;
	}
	InSteer = FMath::Clamp(S, -1.f, 1.f);
	bInStart = InTuck > 0.5f || FMath::Abs(InSteer) > 0.5f || bInPop || Pressed(EKeys::Enter) || bTouch;
	if (RunState == EFrostRun::Finished && (Pressed(EKeys::Enter) || Pressed(EKeys::SpaceBar))) bInRestart = true;
}

void AFrostSkier::AutoPilot()
{
	InTuck = InBrake = 0.f; bInPop = false; bInRestart = false;
	bInStart = bAutoStarted;
	const float Speed = Vel.Size2D();
	FVector Target;
	const float KS = FrostTrack::KickerS();
	const bool bJumpLine = !bAir && TrackS > KS - 5000.f && TrackS < KS + 300.f;
	if (bJumpLine)
	{
		const FVector K = FrostTrack::KickerLocation();
		const float KY = FMath::DegreesToRadians(FrostTrack::KickerYawDeg());
		const FVector KF(FMath::Cos(KY), FMath::Sin(KY), 0.f);
		const float Along = FVector::DotProduct(Pos - K, KF);   // negative before the kicker
		Target = K + KF * FMath::Clamp(Along + 1400.f, -2000.f, 2000.f);
	}
	else
	{
		Target = FrostTrack::Point(TrackS + 900.f + Speed * 0.45f);
	}
	const FVector To = Target - Pos;
	const float Err = FMath::FindDeltaAngleRadians(Yaw, FMath::Atan2(To.Y, To.X));
	InSteer = FMath::Clamp(Err * 2.4f - YawRate * 0.3f, -1.f, 1.f);
	if (bAir) { InSteer = 0.f; return; }
	float MaxCurv = 0.f;
	for (float A = 400.f; A <= 2400.f; A += 400.f) MaxCurv = FMath::Max(MaxCurv, FMath::Abs(FrostTrack::CurvatureAt(TrackS + A)));
	const float Can = FMath::Lerp(TurnRateSlow, TurnRateFast, FMath::Clamp(Speed / 2800.f, 0.f, 1.f));
	const float Need = Speed * MaxCurv;
	if (!bJumpLine && Need > Can * 0.8f) InBrake = FMath::Clamp((Need / Can - 0.8f) * 3.f, 0.f, 1.f);
	else if (FMath::Abs(Err) < 0.1f && Speed < 2500.f) InTuck = 1.f;
}

void AFrostSkier::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	ReadInput(Dt);
	if (bAutoPilot) AutoPilot();
	StateTime += Dt;

	if (bInRestart) { ResetRun(); bInStart = false; }   // the key that restarts must not also start the run
	switch (RunState)
	{
	case EFrostRun::Ready:
		if (bInStart)
		{
			RunState = EFrostRun::Running; StateTime = 0.f;
			FVector F = SkiFwd(); F = (F - GroundN * FVector::DotProduct(F, GroundN)).GetSafeNormal();
			Vel = F * StartPush;
		}
		break;
	case EFrostRun::Crashed:
		if (StateTime > 2.8f) { ResetRun(); if (bAutoPilot) ++AutoRuns; }
		break;
	case EFrostRun::Finished:
		break;
	default:
		RunTime += Dt;
		break;
	}

	const bool bCanMove = RunState == EFrostRun::Running || RunState == EFrostRun::Finished;
	Tuck += ((bCanMove ? InTuck : 0.f) - Tuck) * Damp(6.f, Dt);
	Brake += ((bCanMove ? InBrake : 0.f) - Brake) * Damp(8.f, Dt);
	if (bCanMove)
	{
		Accum += Dt;
		while (Accum >= Step && RunState != EFrostRun::Crashed) { StepPhysics(Step); Accum -= Step; }
		if (RunState == EFrostRun::Crashed) Accum = 0.f;
		SetActorLocation(Pos);

		// where are we on the course?
		const FrostTrack::FQuery Q = FrostTrack::Query(Pos, TrackHint);
		TrackS = Q.S; TrackD = Q.D; TrackHint = Q.Index;
		const float Half = Q.HalfWidth;
		bOffPiste = !bAir && FMath::Abs(TrackD) > Half + 100.f;
		if (!bAir && FMath::Abs(TrackD) < Half + 2000.f) BestS = FMath::Max(BestS, TrackS);
		if (RunState == EFrostRun::Running)
		{
			if (!bAir && FMath::Abs(TrackD) > Half + 4000.f) Crash(TEXT("Lost in the forest"));
			if (!bAir && TrackS >= FrostTrack::FinishS() && FMath::Abs(TrackD) < Half + 800.f) Finish();
		}
		// trees and rocks
		const float Speed = Vel.Size();
		for (int32 i = 0; i < FrostData::NumObstacles && RunState != EFrostRun::Crashed; ++i)
		{
			const FrostData::FObstacle& O = FrostData::Obstacles[i];
			const float Dx = Pos.X - O.X, Dy = Pos.Y - O.Y, R = O.R + 28.f;
			if (Dx * Dx + Dy * Dy < R * R && Pos.Z < O.Z + O.H && Pos.Z > O.Z - 250.f)
			{
				if (Speed > 650.f && RunState == EFrostRun::Running) { Crash(TEXT("Hit a tree")); }
				else
				{
					const FVector Out = FVector(Dx, Dy, 0.f).GetSafeNormal();
					Pos += Out * (R - FMath::Sqrt(Dx * Dx + Dy * Dy) + 2.f);
					Vel = (Vel - Out * FMath::Min(FVector::DotProduct(Vel, Out), 0.f)) * 0.5f;
				}
			}
		}
		// safety nets (5 m wide, plane normal = net local X)
		for (int32 i = 0; i < FrostData::NumNets && RunState != EFrostRun::Crashed; ++i)
		{
			const FrostData::FPropP& Nt = FrostData::Nets[i];
			const FTransform NT(FRotator(0.f, Nt.Yaw + 90.f, 0.f), FVector(Nt.X, Nt.Y, Nt.Z));
			const FVector L = NT.InverseTransformPosition(Pos);
			if (FMath::Abs(L.X) < 45.f && FMath::Abs(L.Y) < 260.f && L.Z > -80.f && L.Z < 170.f)
			{
				const FVector Nn = NT.GetUnitAxis(EAxis::X);
				const float Vn = FVector::DotProduct(Vel, Nn);
				if (FMath::Abs(Vn) > 950.f && RunState == EFrostRun::Running) { Crash(TEXT("Into the safety net")); }
				else
				{
					Vel -= Nn * Vn * 1.5f;
					Pos += Nn * (L.X >= 0.f ? 1.f : -1.f) * (46.f - FMath::Abs(L.X));
				}
			}
		}
	}
	else if (RunState == EFrostRun::Ready)
	{
		SetActorLocation(Pos);
	}

	UpdateVisual(Dt);
	if (RunState != EFrostRun::Crashed) UpdatePose(Dt);
	UpdateEffects(Dt);
	UpdateCamera(Dt);
	UpdateAudio(Dt);
	UpdateAutoShots(Dt);
}

void AFrostSkier::StepPhysics(float Dt)
{
	const bool bFinished = RunState == EFrostRun::Finished;
	const float SpeedNow = Vel.Size();
	Lean += (InSteer - Lean) * Damp(8.f, Dt);
	float TurnRate = FMath::Lerp(TurnRateSlow, TurnRateFast, FMath::Clamp(SpeedNow / 2800.f, 0.f, 1.f));
	TurnRate *= FMath::Lerp(1.f, 0.72f, Tuck) * FMath::Lerp(1.f, 1.3f, Brake);
	if (bAir) TurnRate = 1.6f;
	YawRate = Lean * TurnRate;
	const float DYaw = YawRate * Dt;
	Yaw = FMath::UnwindRadians(Yaw + DYaw);
	PopCooldown -= Dt;

	const float GS = bAir ? 1.f : GroundGravityScale;
	Vel.Z -= G * GS * Dt;
	bool bPopped = false;
	if (!bAir && bInPop && PopCooldown <= 0.f && !bFinished)
	{
		bPopped = true;   // must break the ground-stick tolerance below
		Vel += GroundN * 280.f;
		PopCooldown = 0.7f;
	}
	FVector NewPos = Pos + Vel * Dt;
	float Gz = 0.f; FVector N = FVector::UpVector;
	const bool bHit = TraceGround(NewPos, Gz, N);
	if (bHit && NewPos.Z <= Gz + ((bAir || bPopped) ? 0.f : 1.5f))
	{
		if (bAir)
		{
			// --- landing
			const float Vn = -FVector::DotProduct(Vel, N);
			const FVector Vt = Vel - N * FVector::DotProduct(Vel, N);
			FVector F = SkiFwd(); F = (F - N * FVector::DotProduct(F, N)).GetSafeNormal();
			const float Mis = Vt.Size() > 300.f ? FMath::Acos(FMath::Clamp(FVector::DotProduct(F, Vt.GetSafeNormal()), -1.f, 1.f)) : 0.f;
			bAir = false;
			if (RunState == EFrostRun::Running && Vn > 1150.f) { Pos = NewPos; Pos.Z = Gz; Crash(TEXT("Hard landing")); return; }
			if (RunState == EFrostRun::Running && Mis > 1.0f && AirTime > 0.35f) { Pos = NewPos; Pos.Z = Gz; Crash(TEXT("Landed sideways")); return; }
			if (Mis > 0.15f) Yaw = FMath::Atan2(Vt.Y, Vt.X) + FMath::Sign(FMath::FindDeltaAngleRadians(FMath::Atan2(Vt.Y, Vt.X), Yaw)) * 0.1f;
			LandSquashV += FMath::Clamp(Vn / 700.f, 0.f, 1.6f);
			ShakeV -= FMath::Min(Vn, 1200.f) * 0.11f;
			if (LandSound && AirTime > 0.25f) UGameplayStatics::PlaySound2D(this, LandSound, FMath::Clamp(Vn / 700.f, 0.25f, 1.f));
		}
		NewPos.Z = Gz;
		const float VnOut = FVector::DotProduct(Vel, N);
		if (VnOut < 0.f) Vel -= N * VnOut;
		GroundN = N;
		Pos = NewPos;

		// --- snow forces
		FVector F = SkiFwd(); F = (F - N * FVector::DotProduct(F, N)).GetSafeNormal();
		const FVector R = FVector::CrossProduct(N, F);
		// carving: the edge turns the velocity together with the skis (less when skidding/braking)
		const float CarveFactor = FMath::Lerp(0.97f, 0.35f, Brake) * (bOffPiste ? 0.8f : 1.f);
		FVector Vt = Vel - N * FVector::DotProduct(Vel, N);
		Vt = FQuat(N, DYaw * CarveFactor).RotateVector(Vt);
		float Vf = FVector::DotProduct(Vt, F), Vs = FVector::DotProduct(Vt, R);
		// the edge kills sideways slip (energy lost = skid)
		const float Grip = CarveGrip * (bOffPiste ? 0.6f : 1.f) * FMath::Lerp(1.f, 0.45f, Brake);
		const float VsNew = Vs * FMath::Exp(-Grip * Dt);
		Skid = FMath::Abs(Vs);
		// along the skis: snow friction, air drag, brake, deep snow
		const float Normal = G * GS * FMath::Max(N.Z, 0.2f);
		const float DragK = AirDrag * FMath::Lerp(1.f, TuckDragScale, Tuck) * FMath::Lerp(1.f, 1.6f, Brake);
		float Decel = SnowFriction * Normal + DragK * Vf * Vf + BrakeDecel * Brake;
		if (bOffPiste) Decel += 0.18f * G + 0.00005f * Vf * Vf;
		if (bFinished) Decel += 0.8f * G;
		Decel += FMath::Abs(DYaw / Dt) * FMath::Abs(Vf) * 0.012f;   // carving costs a little speed
		Vf = Vf >= 0.f ? FMath::Max(Vf - Decel * Dt, 0.f) : FMath::Min(Vf + Decel * Dt, 0.f);
		if (RunState == EFrostRun::Running && Brake < 0.1f && FMath::Abs(Vf) < 380.f) Vf += 260.f * Dt;   // skate
		Vf = FMath::Clamp(Vf, -300.f, MaxSpeed);
		Vel = F * Vf + R * VsNew + N * FMath::Max(FVector::DotProduct(Vel, N), 0.f);
	}
	else
	{
		if (!bAir)
		{
			bAir = true; AirTime = 0.f;
			// gentle assist: leaving the kicker lines the jump up with the landing lane
			const FVector K = FrostTrack::KickerLocation();
			if (FVector::DistXY(Pos, K) < 420.f)
			{
				const float Sp = Vel.Size2D();
				const float Cur = FMath::Atan2(Vel.Y, Vel.X);
				const float D = FMath::FindDeltaAngleRadians(Cur, FMath::DegreesToRadians(FrostTrack::KickerYawDeg()));
				if (FMath::Abs(D) < 0.6f)
				{
					const float A = Cur + D * 0.65f;
					Vel.X = FMath::Cos(A) * Sp; Vel.Y = FMath::Sin(A) * Sp; Yaw += D * 0.65f;
				}
			}
		}
		AirTime += Dt;
		Pos = NewPos;
		Vel -= Vel * (AirDrag * 0.5f * Vel.Size()) * Dt;
	}
}

void AFrostSkier::Crash(const FString& Reason)
{
	if (RunState == EFrostRun::Crashed) return;
	RunState = EFrostRun::Crashed;
	StateTime = 0.f;
	Message = Reason;
	UE_LOG(LogFrost, Display, TEXT("FROST crash: %s at s=%.1f v=%.1f"), *Reason, TrackS / 100.f, Vel.Size() / 100.f);
	SetActorLocation(Pos);
	UpdateVisual(0.f);
	Body->SetCollisionProfileName(TEXT("Ragdoll"));
	Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Body->SetSimulatePhysics(true);
	Body->SetAllPhysicsLinearVelocity(Vel * 0.8f + FVector(0, 0, 150.f));
	Body->SetAllPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-250.f, 250.f), FMath::FRandRange(-250.f, 250.f), FMath::FRandRange(-90.f, 90.f)));
	Body->WakeAllRigidBodies();
	const FAttachmentTransformRules Keep = FAttachmentTransformRules::KeepWorldTransform;
	SkiL->AttachToComponent(Body, Keep, TEXT("foot_l"));
	SkiR->AttachToComponent(Body, Keep, TEXT("foot_r"));
	PoleL->AttachToComponent(Body, Keep, TEXT("hand_l"));
	PoleR->AttachToComponent(Body, Keep, TEXT("hand_r"));
	for (int32 i = 0; i < 70; ++i)
	{
		Spray->Emit(Pos + FMath::VRand() * 40.f + FVector(0, 0, 30.f), Vel * 0.3f + FMath::VRand() * 350.f + FVector(0, 0, 250.f), 15.f, 140.f, FMath::FRandRange(0.6f, 1.4f), 0.6f);
	}
	if (CrashSound) UGameplayStatics::PlaySound2D(this, CrashSound, 0.9f);
	Vel = FVector::ZeroVector;
}

void AFrostSkier::Finish()
{
	RunState = EFrostRun::Finished;
	StateTime = 0.f;
	bNewBest = BestTime <= 0.f || RunTime < BestTime;
	if (bNewBest) BestTime = RunTime;
	UE_LOG(LogFrost, Display, TEXT("FROST finish: %.2f s"), RunTime);
	if (FinishSound) UGameplayStatics::PlaySound2D(this, FinishSound, 0.8f);
}

void AFrostSkier::UpdateVisual(float Dt)
{
	const FVector TargetN = bAir ? (GroundN * 0.6f + FVector::UpVector * 0.4f).GetSafeNormal() : GroundN;
	VisN = Dt > 0.f ? (VisN + (TargetN - VisN) * Damp(bAir ? 2.f : 12.f, Dt)).GetSafeNormal() : TargetN;
	const float Speed = Vel.Size();
	float TargetIncl = (bAir || RunState == EFrostRun::Ready) ? 0.f : FMath::Atan(Speed * YawRate / G);
	TargetIncl = FMath::Clamp(TargetIncl, -0.95f, 0.95f);
	Incline += (TargetIncl - Incline) * Damp(7.f, Dt);
	if (FMath::Abs(Lean) > 0.3f)
	{
		const float S = FMath::Sign(Lean);
		if (S != LastLeanSign && !bAir && Speed > 400.f && Dt > 0.f)
		{
			// pole plant with the inside hand at the start of each turn
			if (S > 0.f) PlantR = 0.001f; else PlantL = 0.001f;
			PlantTimer = 0.f;
		}
		LastLeanSign = S;
	}
	PlantTimer += Dt;
	const float Pl = PlantTimer < 0.5f ? FMath::Sin(PI * PlantTimer / 0.5f) : 0.f;
	PlantL = PlantL > 0.f ? (PlantTimer < 0.5f ? FMath::Max(Pl, 0.001f) : 0.f) : 0.f;
	PlantR = PlantR > 0.f ? (PlantTimer < 0.5f ? FMath::Max(Pl, 0.001f) : 0.f) : 0.f;
	SkidYaw += (Brake * 0.9f * (LastLeanSign != 0.f ? LastLeanSign : 1.f) - SkidYaw) * Damp(6.f, Dt);

	const float VisYaw = Yaw + SkidYaw;
	FVector X(FMath::Cos(VisYaw), FMath::Sin(VisYaw), 0.f);
	X = (X - VisN * FVector::DotProduct(X, VisN)).GetSafeNormal();
	const FVector Z = FQuat(X, -Incline).RotateVector(VisN);
	Visual->SetWorldRotation(FRotationMatrix::MakeFromXZ(X, Z).Rotator());
}

void AFrostSkier::UpdatePose(float Dt)
{
	LandSquashV += (-LandSquash * 140.f - LandSquashV * 17.f) * Dt;
	LandSquash = FMath::Clamp(LandSquash + LandSquashV * Dt, -0.2f, 0.9f);
	float TargetCrouch = 0.3f + 0.62f * Tuck + 0.14f * Brake + (bAir ? 0.22f : 0.f) + 0.12f * FMath::Abs(Incline);
	if (RunState == EFrostRun::Ready) TargetCrouch = 0.16f;
	if (RunState == EFrostRun::Finished && Vel.Size() < 200.f) TargetCrouch = 0.08f;
	Crouch += (TargetCrouch - Crouch) * Damp(7.f, Dt);
	ArmsOut += ((bAir ? 0.55f : 0.f) - ArmsOut) * Damp(5.f, Dt);
	LeadFoot += (Lean * 6.f - LeadFoot) * Damp(6.f, Dt);

	const float Stance = 15.f, AnkleZ = 12.1f;
	PoseIn.AnkleL = FVector(Stance, -LeadFoot, AnkleZ);
	PoseIn.AnkleR = FVector(-Stance, LeadFoot, AnkleZ);
	SkiL->SetRelativeLocation(FVector(7.5f + PoseIn.AnkleL.Y, -Stance, 0.f));
	SkiR->SetRelativeLocation(FVector(7.5f + PoseIn.AnkleR.Y, Stance, 0.f));
	PoseIn.Crouch = Crouch;
	PoseIn.Squash = LandSquash;
	PoseIn.Angulation = Incline * 0.45f;
	PoseIn.Counter = Lean * 0.15f + SkidYaw * -0.6f;
	PoseIn.HeadRoll = Incline * 0.6f;
	PoseIn.ArmsOut = ArmsOut;
	PoseIn.PlantL = PlantL;
	PoseIn.PlantR = PlantR;
	Poser.Solve(PoseIn);
	if (UFrostAnimInstance* A = Cast<UFrostAnimInstance>(Body->GetAnimInstance()))
	{
		A->PendingPose = Poser.GetLocalPose();
	}

	// poles: grip in the hand, tip trailing behind the boots (forward and down during a plant)
	if (!Poser.IsValid()) return;
	const TArray<FTransform>& CS = Poser.GetComponentPose();
	const FTransform BodyW = Body->GetComponentTransform();
	const FTransform VisW = Visual->GetComponentTransform();
	auto PlacePole = [&](UStaticMeshComponent* Pole, int32 Hand, int32 Mid, float Side, float Plant)
	{
		if (Hand == INDEX_NONE) return;
		FVector GripCS = CS[Hand].GetLocation();
		if (Mid != INDEX_NONE) GripCS = FMath::Lerp(GripCS, CS[Mid].GetLocation(), 0.6f);
		const FVector GripW = BodyW.TransformPosition(GripCS);
		const FVector TipV = FMath::Lerp(FVector(-50.f, 42.f * Side, 22.f), FVector(45.f, 40.f * Side, -4.f), Plant);
		const FVector TipW = VisW.TransformPosition(TipV);
		const FVector Dir = (TipW - GripW).GetSafeNormal();
		Pole->SetWorldLocationAndRotation(GripW, FQuat::FindBetweenNormals(FVector(0, 0, -1), Dir));
	};
	PlacePole(PoleL, Poser.HandL, Poser.MiddleL, -1.f, PlantL);
	PlacePole(PoleR, Poser.HandR, Poser.MiddleR, 1.f, PlantR);
}

void AFrostSkier::UpdateEffects(float Dt)
{
	const float Speed = Vel.Size();
	const bool bSkiing = (RunState == EFrostRun::Running || RunState == EFrostRun::Finished) && !bAir && Speed > 200.f;
	const FTransform VT = Visual->GetComponentTransform();
	FVector F = SkiFwd(); F = (F - GroundN * FVector::DotProduct(F, GroundN)).GetSafeNormal();
	const FVector R = FVector::CrossProduct(GroundN, F);
	if (bSkiing)
	{
		const float Carve = FMath::Abs(Incline);
		const float SkidAmt = FMath::Clamp(Skid / 350.f, 0.f, 1.5f) + Brake;
		const float Rate = Speed / 100.f * (2.5f + 20.f * Carve + 38.f * SkidAmt) * (bOffPiste ? 2.2f : 1.f);
		SprayAccum += Rate * Dt;
		const FVector Out = R * (YawRate >= 0.f ? -1.f : 1.f);
		int32 Budget = 60;
		while (SprayAccum >= 1.f && Budget-- > 0)
		{
			SprayAccum -= 1.f;
			const float Side = FMath::RandBool() ? -1.f : 1.f;
			const FVector P = VT.TransformPosition(FVector(FMath::FRandRange(-75.f, 15.f), 15.f * Side, 4.f));
			const FVector V = Vel * FMath::FRandRange(0.05f, 0.3f) + Out * (120.f + 480.f * SkidAmt + 300.f * Carve) * FMath::FRandRange(0.3f, 1.f)
				+ FVector(0, 0, FMath::FRandRange(60.f, 220.f + 220.f * SkidAmt)) + FMath::VRand() * 60.f;
			Spray->Emit(P, V, FMath::FRandRange(5.f, 12.f), FMath::FRandRange(45.f, 125.f) * (0.6f + 0.35f * Carve + 0.5f * SkidAmt), FMath::FRandRange(0.35f, 1.0f), 0.42f + 0.4f * FMath::Min(Carve + SkidAmt, 1.f));
			// a few bright snow grains thrown off the edge
			if (Carve + SkidAmt > 0.25f && FMath::FRand() < 0.35f)
			{
				Spray->Emit(P, V * 1.25f + FVector(0, 0, 90.f), FMath::FRandRange(2.5f, 5.f), FMath::FRandRange(2.f, 4.f), FMath::FRandRange(0.4f, 0.9f), 1.f);
			}
		}
		SprayAccum = FMath::Min(SprayAccum, 5.f);
		for (int32 Side = 0; Side < 2; ++Side)
		{
			FVector P = VT.TransformPosition(FVector(7.5f, Side == 0 ? -15.f : 15.f, 0.f));
			P -= GroundN * FVector::DotProduct(P - Pos, GroundN);
			Trails->AddPoint(Side, P, GroundN, R, FMath::Clamp(0.4f + Carve, 0.f, 1.f), true);
		}
	}
	else
	{
		Trails->AddPoint(0, Pos, GroundN, R, 0.f, false);
		Trails->AddPoint(1, Pos, GroundN, R, 0.f, false);
	}
	Trails->Flush();
	Spray->Simulate(Dt, Camera->GetComponentLocation(), Camera->GetComponentQuat());
}

// Spruce dimensions: keep in sync with spruce() in Tools/gen_props.py (heights 11.5 / 8.5 / 14.5 m, radius 0.215 * height)
namespace
{
	const float GTreeH[3] = { 1150.f, 850.f, 1450.f };
	float CanopyRadius(const FrostData::FTreeP& T, float Z)
	{
		const float H = GTreeH[FMath::Clamp(T.V, 0, 2)] * T.Scale;
		const float F = (Z - T.Z) / H;
		if (F < -0.05f || F > 1.f) return 0.f;
		return 0.215f * H * FMath::Pow(1.f - FMath::Clamp(F, 0.f, 1.f), 0.88f) * 0.92f + 25.f;
	}
}

void AFrostSkier::UpdateCamera(float Dt)
{
	const float Speed = Vel.Size();
	const float S01 = FMath::Clamp((Speed - 500.f) / 2300.f, 0.f, 1.f);
	const bool bCrashed = RunState == EFrostRun::Crashed;
	FVector Focus = Pos;
	if (bCrashed) Focus = Body->GetBoneLocation(TEXT("pelvis")) - FVector(0, 0, 80.f);
	FVector Dir = Vel.GetSafeNormal2D();
	if (Speed < 300.f || RunState == EFrostRun::Ready || bCrashed) Dir = bCrashed ? CamDir : SkiFwd();
	if (!bCamInit) CamDir = Dir;
	CamDir = (CamDir + (Dir - CamDir) * Damp(3.2f, Dt)).GetSafeNormal2D();
	CamOrbit = RunState == EFrostRun::Finished ? FMath::Min(CamOrbit + Dt * 0.55f, 2.2f) : 0.f;
	const FVector OrbDir = FQuat(FVector::UpVector, CamOrbit).RotateVector(CamDir);
	const float Dist = FMath::Lerp(370.f, 470.f, S01) + (bCrashed ? 260.f : 0.f);
	const float Height = FMath::Lerp(135.f, 158.f, S01) + (bCrashed ? 140.f : 0.f);
	FVector Desired = Focus - OrbDir * Dist + FVector(0, 0, Height);
	float Gz; FVector Gn;
	if (TraceGround(Desired, Gz, Gn)) Desired.Z = FMath::Max(Desired.Z, Gz + 90.f);
	// keep the camera out of the trees: shorten the boom when a canopy is in the way
	NearTrees.Reset();
	for (int32 i = 0; i < FrostData::NumTrees; ++i)
	{
		const FrostData::FTreeP& T = FrostData::Trees[i];
		if (FMath::Square(T.X - Focus.X) + FMath::Square(T.Y - Focus.Y) < FMath::Square(1600.f)) NearTrees.Add(i);
	}
	const FVector Eye = Focus + FVector(0, 0, 90.f);
	float Clear = 1.f;
	for (int32 k = 1; k <= 16 && Clear >= 1.f; ++k)
	{
		const float F = k / 16.f;
		const FVector P = FMath::Lerp(Eye, Desired, F);
		for (int32 i : NearTrees)
		{
			const FrostData::FTreeP& T = FrostData::Trees[i];
			const float R0 = CanopyRadius(T, Eye.Z);
			if (R0 > 0.f && FVector2D(Eye.X - T.X, Eye.Y - T.Y).Size() < R0 + 20.f) continue;   // skier already brushing this tree
			const float R = CanopyRadius(T, P.Z);
			if (R > 0.f && FVector2D(P.X - T.X, P.Y - T.Y).Size() < R + 30.f) { Clear = FMath::Max(F - 1.f / 16.f, 0.3f); break; }
		}
	}
	CamBoom += (Clear - CamBoom) * Damp(Clear < CamBoom ? 12.f : 2.f, Dt);
	Desired = FMath::Lerp(Eye, Desired, CamBoom);
	const FVector LookTarget = bCrashed ? Focus + FVector(0, 0, 60.f) : Focus + FVector(0, 0, 100.f) + Vel * 0.16f;
	if (!bCamInit) { CamPos = Desired; CamLook = LookTarget; bCamInit = true; }
	CamPos += (Desired - CamPos) * Damp(bCrashed ? 2.5f : 8.f, Dt);
	for (int32 i : NearTrees)
	{
		const FrostData::FTreeP& T = FrostData::Trees[i];
		const float R = CanopyRadius(T, CamPos.Z);
		FVector2D Off(CamPos.X - T.X, CamPos.Y - T.Y);
		const float L = Off.Size();
		if (R > 0.f && L < R && L > 1.f) { Off *= R / L; CamPos.X = T.X + Off.X; CamPos.Y = T.Y + Off.Y; }
	}
	if (TraceGround(CamPos, Gz, Gn)) CamPos.Z = FMath::Max(CamPos.Z, Gz + 60.f);
	CamLook += (LookTarget - CamLook) * Damp(10.f, Dt);

	ShakeV += (-ShakeZ * 260.f - ShakeV * 16.f) * Dt;
	ShakeZ += ShakeV * Dt;
	const float T = GetWorld()->GetTimeSeconds();
	const float Buzz = bAir ? 0.f : S01 * S01 * 0.9f;
	const FVector Noise(FMath::PerlinNoise1D(T * 13.f) * Buzz, FMath::PerlinNoise1D(T * 11.f + 7.f) * Buzz, FMath::PerlinNoise1D(T * 17.f + 3.f) * Buzz + ShakeZ);
	FRotator Rot = (CamLook - CamPos).Rotation();
	const float TargetRoll = FMath::Clamp(YawRate * 2.2f * S01, -5.f, 5.f);
	CamRoll += (TargetRoll - CamRoll) * Damp(4.f, Dt);
	Rot.Roll = CamRoll;
	const float TargetFov = FMath::Lerp(78.f, 95.f, S01) + Tuck * 3.f;
	CamFov += (TargetFov - CamFov) * Damp(3.f, Dt);
	Camera->SetFieldOfView(CamFov);
	Camera->SetWorldLocationAndRotation(CamPos + Noise, Rot);
}

void AFrostSkier::UpdateAudio(float Dt)
{
	const float S01 = FMath::Clamp(Vel.Size() / 3000.f, 0.f, 1.f);
	const bool bMoving = RunState == EFrostRun::Running || RunState == EFrostRun::Finished;
	if (WindAudio->Sound)
	{
		WindAudio->SetVolumeMultiplier(0.04f + 0.9f * S01 * S01);
		WindAudio->SetPitchMultiplier(0.8f + 0.5f * S01);
	}
	if (CarveAudio->Sound)
	{
		const float Skid01 = FMath::Clamp(Skid / 400.f + Brake, 0.f, 1.f);
		const float V = (bMoving && !bAir) ? FMath::Clamp((0.2f + 0.7f * FMath::Abs(Incline) + 0.8f * Skid01) * FMath::Min(S01 * 2.5f, 1.f), 0.f, 1.2f) : 0.f;
		CarveAudio->SetVolumeMultiplier(V);
		CarveAudio->SetPitchMultiplier(0.85f + 0.35f * S01 + 0.15f * Skid01);
	}
}

void AFrostSkier::UpdateAutoShots(float Dt)
{
	if (!bAutoPilot && !bKeyTest) return;
#if WITH_EDITOR
	if (GShaderCompilingManager && GShaderCompilingManager->GetNumRemainingJobs() > 0)
	{
		SettleTime = 0.f;
		LogClock += Dt;
		if (LogClock > 5.f) { LogClock = 0.f; UE_LOG(LogFrost, Display, TEXT("FROST waiting for shaders: %d"), GShaderCompilingManager->GetNumRemainingJobs()); }
		return;
	}
#endif
	SettleTime += Dt;
	if (!bAutoStarted)
	{
		if (SettleTime > 4.f) { bAutoStarted = true; AutoClock = 0.f; UE_LOG(LogFrost, Display, TEXT("FROST autopilot start")); }
		return;
	}
	AutoClock += Dt;
	LogClock += Dt;
	if (bKeyTest)
	{
		// presses real keys through the player controller, so ReadInput is tested end to end
		struct FKeyStep { float T; FKey Key; EInputEvent Ev; };
		static const FKeyStep Steps[] = {
			{ 1.0f, EKeys::W, IE_Pressed }, { 3.0f, EKeys::W, IE_Released },
			{ 3.2f, EKeys::D, IE_Pressed }, { 3.8f, EKeys::D, IE_Released },
			{ 4.2f, EKeys::A, IE_Pressed }, { 5.2f, EKeys::A, IE_Released },
			{ 5.4f, EKeys::SpaceBar, IE_Pressed }, { 5.5f, EKeys::SpaceBar, IE_Released },
			{ 6.4f, EKeys::S, IE_Pressed }, { 7.9f, EKeys::S, IE_Released },
			{ 8.2f, EKeys::R, IE_Pressed }, { 8.3f, EKeys::R, IE_Released },
			{ 9.5f, EKeys::Escape, IE_Pressed } };
		APlayerController* PC = Cast<APlayerController>(GetController());
		while (PC && KeyStep < UE_ARRAY_COUNT(Steps) && AutoClock >= Steps[KeyStep].T)
		{
			const FKeyStep& K = Steps[KeyStep++];
			UE_LOG(LogFrost, Display, TEXT("FROST key %s %s"), *K.Key.ToString(), K.Ev == IE_Pressed ? TEXT("down") : TEXT("up"));
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(K.Key, K.Ev, K.Ev == IE_Pressed ? 1.f : 0.f));
		}
	}
	if (LogClock >= 0.25f)
	{
		LogClock = 0.f;
		UE_LOG(LogFrost, Display, TEXT("FROST t=%.2f state=%d s=%.1f d=%.1f z=%.1f v=%.1f air=%d incl=%.2f skid=%.0f fps=%.0f"),
			AutoClock, (int32)RunState, TrackS / 100.f, TrackD / 100.f, Pos.Z / 100.f, Vel.Size() / 100.f, bAir ? 1 : 0, Incline, Skid, 1.f / FMath::Max(Dt, 1e-3f));
	}
	if (ShotIndex < ShotTimes.Num() && AutoClock >= ShotTimes[ShotIndex])
	{
		const FString File = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Shots") / FString::Printf(TEXT("shot_%02d.png"), ShotIndex));
		FScreenshotRequest::RequestScreenshot(File, false, false);
		UE_LOG(LogFrost, Display, TEXT("FROST shot %s"), *File);
		++ShotIndex;
	}
	if ((RunState == EFrostRun::Finished && StateTime > 3.f) || AutoClock > 80.f || AutoRuns >= 3)
	{
		UE_LOG(LogFrost, Display, TEXT("FROST autopilot done (state=%d time=%.2f)"), (int32)RunState, RunTime);
		FPlatformMisc::RequestExit(false, TEXT("FrostAutoPilot"));
	}
}
