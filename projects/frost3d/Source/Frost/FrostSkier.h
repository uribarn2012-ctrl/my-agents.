#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "FrostPoser.h"
#include "FrostSkier.generated.h"

class USkeletalMeshComponent; class UStaticMeshComponent; class UCameraComponent; class UAudioComponent;
class UFrostSpray; class UFrostTrails; class USoundBase; class UFrostAnimInstance;

UENUM()
enum class EFrostRun : uint8 { Ready, Running, Crashed, Finished };

/**
 * The skier: slope-based ski physics (gravity along the snow, edge grip, snow friction, air drag, jumps),
 * a procedural body pose on the UE5 Mannequin, ski gear, a damped chase camera, snow spray, ski tracks and sound.
 * Controls: A/D or arrows steer, W tuck, S brake, Space pop, R restart. Gamepad and touch zones also work.
 */
UCLASS()
class FROST_API AFrostSkier : public APawn
{
	GENERATED_BODY()
public:
	AFrostSkier();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "Frost") void ResetRun();

	// --- read by the HUD
	EFrostRun GetRunState() const { return RunState; }
	float GetSpeedKmh() const { return Vel.Size() * 0.036f; }
	float GetRunTime() const { return RunTime; }
	float GetBestTime() const { return BestTime; }
	float GetProgress() const;
	bool IsNewBest() const { return bNewBest; }
	bool IsAirborne() const { return bAir; }
	float GetStateTime() const { return StateTime; }
	const FString& GetMessage() const { return Message; }
	bool IsAutoPilot() const { return bAutoPilot; }

	// --- physics tuning (cm, s)
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float GroundGravityScale = 1.3f;
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float SnowFriction = 0.04f;
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float AirDrag = 0.000030f;        // 1/cm  (a = k v^2)
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float TuckDragScale = 0.6f;
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float BrakeDecel = 640.f;
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float CarveGrip = 9.f;
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float CarveEfficiency = 0.94f;
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float TurnRateSlow = 2.3f;         // rad/s
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float TurnRateFast = 1.05f;        // rad/s at 28 m/s
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float StartPush = 800.f;
	UPROPERTY(EditAnywhere, Category = "Frost|Physics") float MaxSpeed = 3400.f;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<USceneComponent> Visual;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> SkiL;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> SkiR;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> BootL;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> BootR;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> Helmet;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> Goggles;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> PoleL;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UStaticMeshComponent> PoleR;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UAudioComponent> WindAudio;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UAudioComponent> CarveAudio;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UFrostSpray> Spray;
	UPROPERTY(VisibleAnywhere, Category = "Frost") TObjectPtr<UFrostTrails> Trails;
	UPROPERTY() TObjectPtr<USoundBase> LandSound;
	UPROPERTY() TObjectPtr<USoundBase> CrashSound;
	UPROPERTY() TObjectPtr<USoundBase> FinishSound;

private:
	// --- simulation state
	FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector;
	FVector GroundN = FVector::UpVector;
	float Yaw = 0.f;            // ski heading (rad)
	float Lean = 0.f;           // smoothed steering (-1..1)
	float YawRate = 0.f;
	float Skid = 0.f;           // lateral slip speed (cm/s)
	float Incline = 0.f;        // body inclination (rad, + = toward the right)
	bool bAir = false;
	float AirTime = 0.f;
	float LandSquash = 0.f, LandSquashV = 0.f;
	float PopCooldown = 0.f;
	bool bOffPiste = false;
	float TrackS = 0.f, TrackD = 0.f, BestS = 0.f;
	int32 TrackHint = -1;
	float Accum = 0.f;

	EFrostRun RunState = EFrostRun::Ready;
	float RunTime = 0.f, StateTime = 0.f, BestTime = 0.f;
	bool bNewBest = false;
	FString Message;

	// --- input
	float InSteer = 0.f, InTuck = 0.f, InBrake = 0.f;
	bool bInPop = false, bInStart = false, bInRestart = false;
	bool bAutoPilot = false;

	// --- visuals
	FFrostPoser Poser;
	FFrostPoseInput PoseIn;
	float Crouch = 0.35f, Tuck = 0.f, Brake = 0.f, ArmsOut = 0.f, PlantL = 0.f, PlantR = 0.f, PlantTimer = 0.f;
	float LastLeanSign = 0.f, SkidYaw = 0.f, LeadFoot = 0.f;
	FVector VisN = FVector::UpVector;
	FTransform BodyRel;
	FTransform PoleRelL, PoleRelR;
	float SprayAccum = 0.f;

	// --- camera
	FVector CamPos = FVector::ZeroVector, CamLook = FVector::ZeroVector, CamDir = FVector::ForwardVector;
	TArray<int32> NearTrees;
	float CamBoom = 1.f;
	float CamFov = 82.f, CamRoll = 0.f, ShakeZ = 0.f, ShakeV = 0.f, CamOrbit = 0.f;
	bool bCamInit = false;

	// --- auto pilot / screenshots (command line: -frostauto -frostshots=1,3,5)
	TArray<float> ShotTimes;
	int32 ShotIndex = 0;
	float AutoClock = 0.f, LogClock = 0.f, SettleTime = 0.f;
	bool bAutoStarted = false, bKeyTest = false;
	int32 KeyStep = 0;
	int32 AutoRuns = 0;

	void ReadInput(float Dt);
	void AutoPilot();
	void StepPhysics(float Dt);
	bool TraceGround(const FVector& At, float& OutZ, FVector& OutN) const;
	void Crash(const FString& Reason);
	void Finish();
	void UpdateVisual(float Dt);
	void UpdatePose(float Dt);
	void UpdateCamera(float Dt);
	void UpdateEffects(float Dt);
	void UpdateAudio(float Dt);
	void UpdateAutoShots(float Dt);
	void AttachGear();
	FVector SkiFwd() const { return FVector(FMath::Cos(Yaw), FMath::Sin(Yaw), 0.f); }
};
