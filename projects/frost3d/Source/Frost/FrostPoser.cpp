#include "FrostPoser.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"

static FQuat TiltTo(const FVector& From, const FVector& To)
{
	return FQuat::FindBetweenNormals(From.GetSafeNormal(), To.GetSafeNormal());
}

int32 FFrostPoser::FindBone(FName Name) const
{
	return Names.IndexOfByKey(Name);
}

int32 FFrostPoser::FirstChild(int32 Bone) const
{
	for (int32 i = Bone + 1; i < Parent.Num(); ++i)
	{
		if (Parent[i] == Bone) return i;
	}
	return INDEX_NONE;
}

bool FFrostPoser::Init(const USkeletalMesh* Mesh)
{
	if (!Mesh) return false;
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	const int32 N = Ref.GetNum();
	Names.SetNum(N); Parent.SetNum(N); RefLocal = Ref.GetRefBonePose(); RefCS.SetNum(N);
	for (int32 i = 0; i < N; ++i)
	{
		Names[i] = Ref.GetBoneName(i);
		Parent[i] = Ref.GetParentIndex(i);
		RefCS[i] = Parent[i] >= 0 ? RefLocal[i] * RefCS[Parent[i]] : RefLocal[i];
	}
	CS = RefCS; Local = RefLocal;

	Pelvis = FindBone("pelvis"); Head = FindBone("head");
	Spine.Reset(); Neck.Reset();
	for (const TCHAR* S : { TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05") })
	{
		const int32 I = FindBone(S); if (I != INDEX_NONE) Spine.Add(I);
	}
	for (const TCHAR* S : { TEXT("neck_01"), TEXT("neck_02") })
	{
		const int32 I = FindBone(S); if (I != INDEX_NONE) Neck.Add(I);
	}
	Chest = Spine.Num() ? Spine.Last() : Pelvis;
	ThighL = FindBone("thigh_l"); CalfL = FindBone("calf_l"); FootL = FindBone("foot_l");
	ThighR = FindBone("thigh_r"); CalfR = FindBone("calf_r"); FootR = FindBone("foot_r");
	UpperArmL = FindBone("upperarm_l"); LowerArmL = FindBone("lowerarm_l"); HandL = FindBone("hand_l");
	UpperArmR = FindBone("upperarm_r"); LowerArmR = FindBone("lowerarm_r"); HandR = FindBone("hand_r");
	MiddleL = FindBone("middle_01_l"); MiddleR = FindBone("middle_01_r");
	if (Pelvis == INDEX_NONE || ThighL == INDEX_NONE || CalfL == INDEX_NONE || FootL == INDEX_NONE || ThighR == INDEX_NONE ||
		CalfR == INDEX_NONE || FootR == INDEX_NONE || UpperArmL == INDEX_NONE || LowerArmL == INDEX_NONE || HandL == INDEX_NONE ||
		UpperArmR == INDEX_NONE || LowerArmR == INDEX_NONE || HandR == INDEX_NONE)
	{
		Parent.Reset();
		return false;
	}
	HipMidRef = (RefCS[ThighL].GetLocation() + RefCS[ThighR].GetLocation()) * 0.5f;
	LegLen = FVector::Dist(RefCS[ThighL].GetLocation(), RefCS[CalfL].GetLocation()) + FVector::Dist(RefCS[CalfL].GetLocation(), RefCS[FootL].GetLocation());

	auto ArmBend = [&](int32 U, int32 L, int32 H, float Side)
	{
		const FVector A = RefCS[U].GetLocation(), B = RefCS[L].GetLocation(), C = RefCS[H].GetLocation();
		const FVector Dir = (C - A).GetSafeNormal();
		FVector E = (B - A) - Dir * FVector::DotProduct(B - A, Dir);
		return E.SizeSquared() > 1.f ? E.GetSafeNormal() : FVector(Side, -1, 0).GetSafeNormal();
	};
	ArmBendRefL = ArmBend(UpperArmL, LowerArmL, HandL, 1.f);
	ArmBendRefR = ArmBend(UpperArmR, LowerArmR, HandR, -1.f);

	// finger curl: pick the sign that brings the middle finger toward the thumb (a fist), per hand
	FingerCurl.Reset(); LeftHandFingers.Reset();
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const TCHAR* Sfx = Side == 0 ? TEXT("_l") : TEXT("_r");
		const int32 Idx1 = FindBone(*FString::Printf(TEXT("index_01%s"), Sfx));
		const int32 Pky1 = FindBone(*FString::Printf(TEXT("pinky_01%s"), Sfx));
		const int32 Mid1 = FindBone(*FString::Printf(TEXT("middle_01%s"), Sfx));
		const int32 Mid2 = FindBone(*FString::Printf(TEXT("middle_02%s"), Sfx));
		const int32 Th2 = FindBone(*FString::Printf(TEXT("thumb_02%s"), Sfx));
		if (Idx1 == INDEX_NONE || Pky1 == INDEX_NONE || Mid1 == INDEX_NONE || Mid2 == INDEX_NONE || Th2 == INDEX_NONE) continue;
		const FVector Axis = (RefCS[Pky1].GetLocation() - RefCS[Idx1].GetLocation()).GetSafeNormal();
		(Side == 0 ? FingerAxisRefL : FingerAxisRefR) = Axis;
		const FVector Piv = RefCS[Mid1].GetLocation(), Tip = RefCS[Mid2].GetLocation(), Th = RefCS[Th2].GetLocation();
		const FVector Plus = Piv + FQuat(Axis, 1.0f).RotateVector(Tip - Piv);
		const FVector Minus = Piv + FQuat(Axis, -1.0f).RotateVector(Tip - Piv);
		const float Sign = FVector::DistSquared(Plus, Th) < FVector::DistSquared(Minus, Th) ? 1.f : -1.f;
		for (const TCHAR* F : { TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky") })
		{
			const float Ang[3] = { 1.05f, 1.35f, 0.9f };
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 B = FindBone(*FString::Printf(TEXT("%s_0%d%s"), F, k + 1, Sfx));
				if (B != INDEX_NONE) { FingerCurl.Add(B, Ang[k] * Sign); if (Side == 0) LeftHandFingers.Add(B); }
			}
		}
		const int32 T2 = FindBone(*FString::Printf(TEXT("thumb_02%s"), Sfx));
		const int32 T3 = FindBone(*FString::Printf(TEXT("thumb_03%s"), Sfx));
		if (T2 != INDEX_NONE) { FingerCurl.Add(T2, 0.35f * Sign); if (Side == 0) LeftHandFingers.Add(T2); }
		if (T3 != INDEX_NONE) { FingerCurl.Add(T3, 0.5f * Sign); if (Side == 0) LeftHandFingers.Add(T3); }
	}
	return true;
}

FVector FFrostPoser::SolveMid(const FVector& A, FVector& T, float L1, float L2, const FVector& Pole)
{
	FVector AT = T - A;
	float D = AT.Size();
	const FVector Dir = D > KINDA_SMALL_NUMBER ? AT / D : FVector(0, 0, -1);
	D = FMath::Clamp(D, FMath::Abs(L1 - L2) + 0.5f, L1 + L2 - 0.05f);
	T = A + Dir * D;
	const float Along = (L1 * L1 - L2 * L2 + D * D) / (2.f * D);
	const float H = FMath::Sqrt(FMath::Max(L1 * L1 - Along * Along, 0.f));
	FVector P = Pole - Dir * FVector::DotProduct(Pole, Dir);
	P = P.GetSafeNormal();
	return A + Dir * Along + P * H;
}

FQuat FFrostPoser::AlignFrames(const FVector& FromDir, const FVector& FromBend, const FVector& ToDir, const FVector& ToBend)
{
	const FQuat A = FRotationMatrix::MakeFromXY(FromDir, FromBend).ToQuat();
	const FQuat B = FRotationMatrix::MakeFromXY(ToDir, ToBend).ToQuat();
	return B * A.Inverse();
}

void FFrostPoser::Solve(const FFrostPoseInput& In)
{
	if (!IsValid()) return;
	const int32 N = Parent.Num();
	const float C = FMath::Clamp(In.Crouch + In.Squash * 0.6f, 0.f, 1.15f);

	// --- hips: place the hip midpoint above/behind the ankles at the leg reach for this crouch
	const FVector AnkleMid = (In.AnkleL + In.AnkleR) * 0.5f;
	const float Reach = LegLen * FMath::Lerp(0.90f, 0.55f, FMath::Min(C, 1.f)) - FMath::Max(C - 1.f, 0.f) * 8.f;
	const float Back = FMath::Lerp(-7.f, -20.f, FMath::Min(C, 1.f));
	const FVector HipMid = AnkleMid + FVector(0.f, Back, FMath::Sqrt(FMath::Max(Reach * Reach - Back * Back, 100.f)));
	const float PelvisTilt = FMath::DegreesToRadians(FMath::Lerp(12.f, 42.f, FMath::Min(C, 1.f)));
	const float SpineTilt = FMath::DegreesToRadians(FMath::Lerp(14.f, 46.f, FMath::Min(C, 1.f)));
	const float Fwd = PelvisTilt + SpineTilt;

	AnkleTL = In.AnkleL; AnkleTR = In.AnkleR;

	for (int32 i = 0; i < N; ++i)
	{
		const int32 P = Parent[i];
		CS[i] = P >= 0 ? RefLocal[i] * CS[P] : RefLocal[i];

		if (i == Pelvis)
		{
			const FQuat Tilt = TiltTo(FVector(0, 0, 1), FVector(0, FMath::Sin(PelvisTilt), FMath::Cos(PelvisTilt)));
			CS[i].SetRotation(Tilt * RefCS[i].GetRotation());
			// move so that the hip midpoint lands on target (thighs hang off the rotated pelvis)
			const FVector HipNow = Tilt.RotateVector(HipMidRef - RefCS[i].GetLocation()) + RefCS[i].GetLocation();
			CS[i].SetLocation(RefCS[i].GetLocation() + (HipMid - HipNow));
		}
		else if (Spine.Contains(i))
		{
			const float K = 1.f / FMath::Max(Spine.Num(), 1);
			const FQuat Bend = TiltTo(FVector(0, 0, 1), FVector(0, FMath::Sin(SpineTilt * K), FMath::Cos(SpineTilt * K)));
			const FQuat Side = TiltTo(FVector(0, 0, 1), FVector(FMath::Sin(In.Angulation * K), 0, FMath::Cos(In.Angulation * K)));
			const FQuat Twist(FVector(0, 0, 1), -In.Counter * K);
			CS[i].SetRotation(Twist * Side * Bend * CS[i].GetRotation());
		}
		else if (Neck.Contains(i) || i == Head)
		{
			const float K = (i == Head) ? 0.45f : 0.55f / FMath::Max(Neck.Num(), 1);
			const float BackTilt = -Fwd * 0.8f * K;
			const float Roll = (In.HeadRoll - In.Angulation) * K;
			const FQuat Q = TiltTo(FVector(0, 0, 1), FVector(FMath::Sin(Roll), FMath::Sin(BackTilt), FMath::Cos(BackTilt) * FMath::Cos(Roll)));
			CS[i].SetRotation(Q * CS[i].GetRotation());
		}
		else if (i == ThighL || i == ThighR)
		{
			const bool bL = i == ThighL;
			const int32 Calf = bL ? CalfL : CalfR, Foot = bL ? FootL : FootR;
			const FVector A = CS[i].GetLocation();
			const FVector K0 = ChildPos(Calf, CS[i]);
			const FVector F0 = (RefLocal[Foot] * (RefLocal[Calf] * CS[i])).GetLocation();
			const float L1 = FVector::Dist(A, K0), L2 = FVector::Dist(K0, F0);
			FVector& T = bL ? AnkleTL : AnkleTR;
			const FVector Pole = FVector(bL ? 0.18f : -0.18f, 1.f, 0.f);
			const FVector K = SolveMid(A, T, L1, L2, Pole);
			const FVector Dir0 = (K0 - A).GetSafeNormal(), Dir1 = (K - A).GetSafeNormal();
			FVector Bend1 = (K - A) - (T - A).GetSafeNormal() * FVector::DotProduct(K - A, (T - A).GetSafeNormal());
			Bend1 = Bend1.SizeSquared() > 0.25f ? Bend1.GetSafeNormal() : Pole.GetSafeNormal();
			const FQuat R = AlignFrames(Dir0, FVector(0, 1, 0), Dir1, Bend1);
			CS[i].SetRotation(R * CS[i].GetRotation());
			(bL ? KneeL : KneeR) = K; (bL ? BendKneeL : BendKneeR) = Bend1;
		}
		else if (i == CalfL || i == CalfR)
		{
			const bool bL = i == CalfL;
			const int32 Foot = bL ? FootL : FootR;
			const FVector K = CS[i].GetLocation();
			const FVector F0 = ChildPos(Foot, CS[i]);
			const FVector T = bL ? AnkleTL : AnkleTR;
			const FVector Bend = bL ? BendKneeL : BendKneeR;
			const FQuat R = AlignFrames((F0 - K).GetSafeNormal(), Bend, (T - K).GetSafeNormal(), Bend);
			CS[i].SetRotation(R * CS[i].GetRotation());
		}
		else if (i == FootL || i == FootR)
		{
			CS[i].SetRotation(RefCS[i].GetRotation());   // flat on the ski
		}
		else if (i == UpperArmL || i == UpperArmR)
		{
			const bool bL = i == UpperArmL;
			const float S = bL ? 1.f : -1.f;
			const int32 Low = bL ? LowerArmL : LowerArmR, Hand = bL ? HandL : HandR;
			// hand target in the chest frame (moves with the bending torso)
			const FQuat ChestDelta = CS[Chest].GetRotation() * RefCS[Chest].GetRotation().Inverse();
			const float Plant = bL ? In.PlantL : In.PlantR;
			FVector Off = FMath::Lerp(FVector(30.f * S, 30.f, -44.f), FVector(17.f * S, 40.f, -28.f), FMath::Min(C, 1.f));
			Off = FMath::Lerp(Off, FVector(52.f * S, 12.f, -22.f), In.ArmsOut);
			Off += FVector(2.f * S, 16.f, -6.f) * Plant;
			FVector T = CS[Chest].GetLocation() + ChestDelta.RotateVector(Off);
			const FVector A = CS[i].GetLocation();
			const FVector E0 = ChildPos(Low, CS[i]);
			const FVector H0 = (RefLocal[Hand] * (RefLocal[Low] * CS[i])).GetLocation();
			const float L1 = FVector::Dist(A, E0), L2 = FVector::Dist(E0, H0);
			const FVector Pole = FVector(0.85f * S, -0.55f, -0.45f);
			const FVector E = SolveMid(A, T, L1, L2, Pole);
			const FVector RefDir = (H0 - A).GetSafeNormal();
			FVector RefBendNow = (E0 - A) - RefDir * FVector::DotProduct(E0 - A, RefDir);
			RefBendNow = RefBendNow.SizeSquared() > 0.25f ? RefBendNow.GetSafeNormal() : (CS[i].GetRotation() * RefCS[i].GetRotation().Inverse()).RotateVector(bL ? ArmBendRefL : ArmBendRefR);
			const FVector Dir1 = (T - A).GetSafeNormal();
			FVector Bend1 = (E - A) - Dir1 * FVector::DotProduct(E - A, Dir1);
			Bend1 = Bend1.SizeSquared() > 0.25f ? Bend1.GetSafeNormal() : Pole.GetSafeNormal();
			// rotate the whole arm so the shoulder->hand line and the elbow side match, then fix the upper arm direction
			const FQuat R = AlignFrames(RefDir, RefBendNow, Dir1, Bend1);
			CS[i].SetRotation(R * CS[i].GetRotation());
			const FVector E1 = ChildPos(Low, CS[i]);
			CS[i].SetRotation(FQuat::FindBetweenVectors(E1 - A, E - A) * CS[i].GetRotation());
			(bL ? ElbowL : ElbowR) = E; (bL ? WristTL : WristTR) = T; (bL ? BendElbowL : BendElbowR) = Bend1;
		}
		else if (i == LowerArmL || i == LowerArmR)
		{
			const bool bL = i == LowerArmL;
			const int32 Hand = bL ? HandL : HandR;
			const FVector E = CS[i].GetLocation();
			const FVector H0 = ChildPos(Hand, CS[i]);
			const FVector T = bL ? WristTL : WristTR;
			CS[i].SetRotation(FQuat::FindBetweenVectors(H0 - E, T - E) * CS[i].GetRotation());
		}
		else if (const float* Curl = FingerCurl.Find(i))
		{
			const bool bL = LeftHandFingers.Contains(i);
			const int32 Hand = bL ? HandL : HandR;
			const FQuat HandDelta = CS[Hand].GetRotation() * RefCS[Hand].GetRotation().Inverse();
			const FVector Axis = HandDelta.RotateVector(bL ? FingerAxisRefL : FingerAxisRefR);
			CS[i].SetRotation(FQuat(Axis, *Curl) * CS[i].GetRotation());
		}
		Local[i] = P >= 0 ? CS[i].GetRelativeTransform(CS[P]) : CS[i];
	}
}
