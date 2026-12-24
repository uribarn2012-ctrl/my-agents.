#pragma once
#include "CoreMinimal.h"

class USkeletalMesh;

/** Inputs for the procedural ski pose. Component space of the Manny mesh: +Y forward, +X left, +Z up, cm. */
struct FFrostPoseInput
{
	float Crouch = 0.35f;      // 0 = tall athletic stance, 1 = deep tuck
	float Squash = 0.f;        // extra knee compression from landings (0..1)
	float Angulation = 0.f;    // radians, + tilts the upper body toward +X (left)
	float Counter = 0.f;       // radians, upper body twist (+ = chest turns toward +X)
	float HeadRoll = 0.f;      // radians, keeps the eyes level against the body inclination
	float ArmsOut = 0.f;       // 0..1 arms spread for balance (air)
	float PlantL = 0.f;        // 0..1 pole plant reach, left hand
	float PlantR = 0.f;
	FVector AnkleL = FVector(15, 0, 12);  // ankle targets
	FVector AnkleR = FVector(-15, 0, 12);
};

/** Small two-bone-IK + FK poser that turns the inputs above into a full skeleton pose (no animation assets needed). */
class FFrostPoser
{
public:
	bool Init(const USkeletalMesh* Mesh);
	bool IsValid() const { return Parent.Num() > 0 && Pelvis != INDEX_NONE; }
	void Solve(const FFrostPoseInput& In);

	const TArray<FTransform>& GetLocalPose() const { return Local; }
	const TArray<FTransform>& GetComponentPose() const { return CS; }
	const TArray<FTransform>& GetRefComponentPose() const { return RefCS; }
	int32 FindBone(FName Name) const;

	// handy indices
	int32 Pelvis = INDEX_NONE, Head = INDEX_NONE, HandL = INDEX_NONE, HandR = INDEX_NONE, FootL = INDEX_NONE, FootR = INDEX_NONE;
	int32 MiddleL = INDEX_NONE, MiddleR = INDEX_NONE;

private:
	TArray<FName> Names;
	TArray<int32> Parent;
	TArray<FTransform> RefLocal, RefCS, CS, Local;
	TArray<int32> Spine, Neck;
	int32 ThighL = INDEX_NONE, CalfL = INDEX_NONE, ThighR = INDEX_NONE, CalfR = INDEX_NONE;
	int32 UpperArmL = INDEX_NONE, LowerArmL = INDEX_NONE, UpperArmR = INDEX_NONE, LowerArmR = INDEX_NONE;
	int32 Chest = INDEX_NONE;
	TMap<int32, float> FingerCurl;       // bone -> curl angle (radians, signed per hand)
	TSet<int32> LeftHandFingers;
	FVector FingerAxisRefL = FVector(0, 1, 0), FingerAxisRefR = FVector(0, 1, 0);
	FVector ArmBendRefL, ArmBendRefR;
	FVector HipMidRef;
	float LegLen = 85.f;

	// per-solve scratch
	FVector KneeL, KneeR, AnkleTL, AnkleTR, ElbowL, ElbowR, WristTL, WristTR;
	FVector BendKneeL, BendKneeR, BendElbowL, BendElbowR;

	static FVector SolveMid(const FVector& A, FVector& T, float L1, float L2, const FVector& Pole);
	static FQuat AlignFrames(const FVector& FromDir, const FVector& FromBend, const FVector& ToDir, const FVector& ToBend);
	FVector ChildPos(int32 Child, const FTransform& ParentCS) const { return (RefLocal[Child] * ParentCS).GetLocation(); }
	int32 FirstChild(int32 Bone) const;
};
