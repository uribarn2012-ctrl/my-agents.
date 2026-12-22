#include "FrostTrails.h"

UFrostTrails::UFrostTrails(const FObjectInitializer& ObjectInitializer) : Super(ObjectInitializer)
{
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetCastShadow(false);
	SetUsingAbsoluteLocation(true);
	SetUsingAbsoluteRotation(true);
	SetUsingAbsoluteScale(true);
	bUseAsyncCooking = true;
	SetGenerateOverlapEvents(false);
}

void UFrostTrails::AddPoint(int32 Side, const FVector& Pos, const FVector& Normal, const FVector& Right, float Depth, bool bContact)
{
	FStrip& S = Cur[Side];
	if (!bContact)
	{
		if (S.Pts.Num()) Close(Side);
		return;
	}
	if (S.Pts.Num())
	{
		const FPt& L = S.Pts.Last();
		const float D = FVector::Dist(L.P, Pos);
		if (D < Spacing) return;
		if (D > Spacing * 6.f) { Close(Side); }
	}
	FPt P; P.P = Pos; P.N = Normal; P.R = Right; P.Depth = Depth;
	P.Dist = S.Pts.Num() ? S.Pts.Last().Dist + FVector::Dist(S.Pts.Last().P, Pos) : 0.f;
	S.Pts.Add(P);
	S.bDirty = true;
	if (S.Pts.Num() >= PointsPerSection)
	{
		const FPt Keep = S.Pts.Last();
		Close(Side);
		S.Pts.Add(Keep);   // continue seamlessly
	}
}

void UFrostTrails::Close(int32 Side)
{
	FStrip& S = Cur[Side];
	if (S.Pts.Num() >= 2) Build(S);
	S.Pts.Reset();
	S.Section = -1;
	S.bDirty = false;
}

void UFrostTrails::Flush()
{
	for (FStrip& S : Cur)
	{
		if (S.bDirty && S.Pts.Num() >= 2) Build(S);
		S.bDirty = false;
	}
}

void UFrostTrails::Build(FStrip& S)
{
	if (S.Section < 0)
	{
		S.Section = NextSection;
		NextSection = (NextSection + 1) % MaxSections;
		ClearMeshSection(S.Section);
	}
	const int32 N = S.Pts.Num();
	TArray<FVector> V; TArray<int32> Tri; TArray<FVector> Nrm; TArray<FVector2D> UV; TArray<FLinearColor> Col; TArray<FProcMeshTangent> Tan;
	V.Reserve(N * 2); Nrm.Reserve(N * 2); UV.Reserve(N * 2); Col.Reserve(N * 2); Tan.Reserve(N * 2); Tri.Reserve((N - 1) * 6);
	for (int32 i = 0; i < N; ++i)
	{
		const FPt& P = S.Pts[i];
		const float EndFade = FMath::Min(1.f, FMath::Min(P.Dist, S.Pts.Last().Dist - P.Dist) / 60.f + 0.35f);
		const FVector Up = P.N * 1.0f;
		V.Add(P.P - P.R * Width * 0.5f + Up); V.Add(P.P + P.R * Width * 0.5f + Up);
		Nrm.Add(P.N); Nrm.Add(P.N);
		UV.Add(FVector2D(0, P.Dist / 100.f)); UV.Add(FVector2D(1, P.Dist / 100.f));
		const FLinearColor C(P.Depth, 0, 0, EndFade);
		Col.Add(C); Col.Add(C);
		Tan.Add(FProcMeshTangent(P.R, false)); Tan.Add(FProcMeshTangent(P.R, false));
		if (i > 0)
		{
			const int32 B = (i - 1) * 2;
			Tri.Append({ B, B + 1, B + 2, B + 1, B + 3, B + 2 });
		}
	}
	CreateMeshSection_LinearColor(S.Section, V, Tri, Nrm, UV, Col, Tan, false);
	if (TrailMaterial) SetMaterial(S.Section, TrailMaterial);
}

void UFrostTrails::ClearAll()
{
	ClearAllMeshSections();
	Cur[0] = FStrip(); Cur[1] = FStrip();
	NextSection = 0;
}
