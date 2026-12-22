#include "FrostTrack.h"
#include "FrostTrackData.h"

namespace FrostTrack
{
	int32 Num() { return FrostData::TrackCount; }
	float Length() { return (FrostData::TrackCount - 1) * FrostData::TrackStep; }

	static float Sample(const float* Arr, float S)
	{
		const float F = FMath::Clamp(S / FrostData::TrackStep, 0.f, float(FrostData::TrackCount - 1));
		const int32 I = FMath::Min(int32(F), FrostData::TrackCount - 2);
		const float T = F - I;
		return FMath::Lerp(Arr[I], Arr[I + 1], T);
	}

	FVector Point(float S, float D)
	{
		const float H = Sample(FrostData::TrackHeading, S);
		const FVector C(Sample(FrostData::TrackX, S), Sample(FrostData::TrackY, S), Sample(FrostData::TrackZ, S));
		return C + FVector(-FMath::Sin(H), FMath::Cos(H), 0.f) * D;
	}

	float HeadingAt(float S) { return Sample(FrostData::TrackHeading, S); }
	float HalfWidthAt(float S) { return Sample(FrostData::TrackHalfWidth, S); }
	float CurvatureAt(float S) { return Sample(FrostData::TrackCurv, S); }
	float FinishS() { return FrostData::FinishS; }
	float KickerS() { return FrostData::KickerS; }
	FVector KickerLocation() { return FVector(FrostData::KickerX, FrostData::KickerY, FrostData::KickerZ); }
	float KickerYawDeg() { return FrostData::KickerYaw; }

	FQuery Query(const FVector& P, int32 Hint)
	{
		const int32 N = FrostData::TrackCount;
		// full search: cheap (a few hundred points) and robust when a jump skips part of the course
		const int32 Lo = 0, Hi = N - 1;
		int32 Best = Lo; float BestD = TNumericLimits<float>::Max();
		for (int32 i = Lo; i <= Hi; ++i)
		{
			const float Dx = P.X - FrostData::TrackX[i], Dy = P.Y - FrostData::TrackY[i];
			const float D2 = Dx * Dx + Dy * Dy;
			if (D2 < BestD) { BestD = D2; Best = i; }
		}
		const float H = FrostData::TrackHeading[Best];
		const float Dx = P.X - FrostData::TrackX[Best], Dy = P.Y - FrostData::TrackY[Best];
		const float Along = Dx * FMath::Cos(H) + Dy * FMath::Sin(H);
		FQuery Q;
		Q.Index = Best;
		Q.S = FMath::Clamp(Best * FrostData::TrackStep + FMath::Clamp(Along, -FrostData::TrackStep * 0.5f, FrostData::TrackStep * 0.5f), 0.f, Length());
		Q.D = -Dx * FMath::Sin(H) + Dy * FMath::Cos(H);
		Q.HalfWidth = FrostData::TrackHalfWidth[Best];
		Q.Heading = H;
		return Q;
	}
}
