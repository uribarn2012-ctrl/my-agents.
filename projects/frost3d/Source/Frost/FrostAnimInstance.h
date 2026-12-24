#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "FrostAnimInstance.generated.h"

/** Proxy that outputs the procedural ski pose computed on the game thread (local space, mesh bone order). */
struct FFrostAnimInstanceProxy : public FAnimInstanceProxy
{
	FFrostAnimInstanceProxy() {}
	FFrostAnimInstanceProxy(UAnimInstance* InInstance) : FAnimInstanceProxy(InInstance) {}
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	TArray<FTransform> LocalPose;   // indexed by mesh bone index
};

/** Native anim instance: no anim graph, the pose comes from AFrostSkier's procedural poser. */
UCLASS(Transient, NotBlueprintable)
class FROST_API UFrostAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	/** Local-space bone transforms in mesh bone order. */
	TArray<FTransform> PendingPose;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FFrostAnimInstanceProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete static_cast<FFrostAnimInstanceProxy*>(InProxy); }
	friend struct FFrostAnimInstanceProxy;
};
