#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FrostEnvironment.generated.h"

class UDirectionalLightComponent; class USkyAtmosphereComponent; class USkyLightComponent;
class UExponentialHeightFogComponent; class UVolumetricCloudComponent; class UPostProcessComponent;

/** Sun, sky, fog, clouds and the global post process for the mountain. Tweak values in the Details panel. */
UCLASS()
class FROST_API AFrostEnvironment : public AActor
{
	GENERATED_BODY()
public:
	AFrostEnvironment();
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Frost") TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Frost") TObjectPtr<USkyAtmosphereComponent> Atmosphere;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Frost") TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Frost") TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Frost") TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Frost") TObjectPtr<UPostProcessComponent> Post;

	/** Sun elevation above the horizon (degrees). */
	UPROPERTY(EditAnywhere, Category = "Frost|Sun") float SunElevation = 17.f;
	/** Sun azimuth (degrees, 0 = sun straight down the fall line in front of the skier). */
	UPROPERTY(EditAnywhere, Category = "Frost|Sun") float SunAzimuth = -38.f;
	UPROPERTY(EditAnywhere, Category = "Frost|Sun") float SunLux = 90000.f;
	/** Manual exposure (EV100-like compensation, more negative = darker). */
	UPROPERTY(EditAnywhere, Category = "Frost|Camera") float Exposure = -13.45f;
	UPROPERTY(EditAnywhere, Category = "Frost|Clouds") bool bClouds = true;
};
