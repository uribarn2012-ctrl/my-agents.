#include "FrostAnimInstance.h"
#include "Animation/AnimNodeBase.h"

void FFrostAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (const UFrostAnimInstance* A = Cast<UFrostAnimInstance>(InAnimInstance))
	{
		LocalPose = A->PendingPose;
	}
}

bool FFrostAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	FCompactPose& Pose = Output.Pose;
	const FBoneContainer& BC = Pose.GetBoneContainer();
	if (LocalPose.Num() == 0)
	{
		Pose.ResetToRefPose();
		return true;
	}
	for (FCompactPoseBoneIndex I : Pose.ForEachBoneIndex())
	{
		const int32 MeshIndex = BC.MakeMeshPoseIndex(I).GetInt();
		Pose[I] = LocalPose.IsValidIndex(MeshIndex) ? LocalPose[MeshIndex] : BC.GetRefPoseTransform(I);
	}
	return true;
}
