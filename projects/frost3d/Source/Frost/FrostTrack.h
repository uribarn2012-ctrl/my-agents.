#pragma once
#include "CoreMinimal.h"

/** Query helpers over the generated track centerline (FrostTrackData.h). All values in cm / radians. */
namespace FrostTrack
{
	struct FQuery
	{
		float S = 0.f;          // distance along the centerline
		float D = 0.f;          // signed lateral offset (+ = right of travel direction)
		float HalfWidth = 0.f;  // groomed piste half width at S
		float Heading = 0.f;    // centerline yaw (radians)
		int32 Index = 0;
	};

	FROST_API int32 Num();
	FROST_API float Length();
	FROST_API FQuery Query(const FVector& P, int32 Hint = -1);
	FROST_API FVector Point(float S, float D = 0.f);
	FROST_API float HeadingAt(float S);
	FROST_API float HalfWidthAt(float S);
	FROST_API float CurvatureAt(float S);
	FROST_API float FinishS();
	FROST_API float KickerS();
	FROST_API FVector KickerLocation();
	FROST_API float KickerYawDeg();
}
