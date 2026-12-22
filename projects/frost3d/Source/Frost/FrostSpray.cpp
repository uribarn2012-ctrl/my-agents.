#include "FrostSpray.h"

UFrostSpray::UFrostSpray()
{
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetCastShadow(false);
	SetUsingAbsoluteLocation(true);
	SetUsingAbsoluteRotation(true);
	SetUsingAbsoluteScale(true);
	NumCustomDataFloats = 2;
	bAffectDistanceFieldLighting = false;
	SetGenerateOverlapEvents(false);
}

void UFrostSpray::Emit(const FVector& Pos, const FVector& Vel, float Size0, float Size1, float Life, float Alpha)
{
	if (Parts.Num() >= MaxParticles)
	{
		Parts.RemoveAtSwap(FMath::RandRange(0, Parts.Num() - 1));
	}
	FPart& P = Parts.AddDefaulted_GetRef();
	P.P = Pos; P.V = Vel; P.Age = 0.f; P.Life = FMath::Max(Life, 0.05f); P.S0 = Size0; P.S1 = Size1;
	P.Rot = FMath::FRandRange(0.f, 2.f * PI); P.RotV = FMath::FRandRange(-1.5f, 1.5f); P.A = Alpha;
}

void UFrostSpray::Simulate(float Dt, const FVector& CamLoc, const FQuat& CamRot)
{
	if (!GetStaticMesh()) return;
	if (!bPool)
	{
		SetWorldTransform(FTransform::Identity);
		TArray<FTransform> Init; Init.Init(FTransform(FQuat::Identity, FVector(0, 0, -1e6f), FVector(0.001f)), MaxParticles);
		ClearInstances();
		AddInstances(Init, false, true);
		bPool = true;
	}
	const float DragK = FMath::Exp(-Drag * Dt);
	for (int32 i = Parts.Num() - 1; i >= 0; --i)
	{
		FPart& P = Parts[i];
		P.Age += Dt;
		if (P.Age >= P.Life) { Parts.RemoveAtSwap(i); continue; }
		P.V = P.V * DragK + FVector(0, 0, Gravity * Dt);
		P.P += P.V * Dt;
		P.Rot += P.RotV * Dt;
	}
	Xf.SetNum(MaxParticles);
	const FVector Hidden(0, 0, -1e6f);
	for (int32 i = 0; i < MaxParticles; ++i)
	{
		if (i < Parts.Num())
		{
			const FPart& P = Parts[i];
			const float T = P.Age / P.Life;
			const float S = FMath::Lerp(P.S0, P.S1, FMath::Sqrt(T)) / 100.f;   // quad is 1 m
			const FQuat Q = CamRot * FQuat(FVector(1, 0, 0), P.Rot);
			Xf[i] = FTransform(Q, P.P, FVector(S));
			const float Fade = FMath::Min(T * 9.f, 1.f) * FMath::Pow(1.f - T, 1.35f);
			const float Data[2] = { P.A * Fade, T };
			SetCustomData(i, MakeArrayView(Data, 2), false);
		}
		else
		{
			Xf[i] = FTransform(FQuat::Identity, Hidden, FVector(0.001f));
		}
	}
	BatchUpdateInstancesTransforms(0, Xf, true, true, true);
}
