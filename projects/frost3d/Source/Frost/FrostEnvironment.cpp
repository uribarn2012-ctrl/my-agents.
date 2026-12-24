#include "FrostEnvironment.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Components/PostProcessComponent.h"

AFrostEnvironment::AFrostEnvironment()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(RootComponent);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->SetAtmosphereSunLight(true);
	Sun->SetCastShadows(true);
	Sun->SetLightSourceAngle(1.1f);
	Sun->SetLightColor(FLinearColor(1.0f, 0.985f, 0.96f));

	Atmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Atmosphere"));
	Atmosphere->SetupAttachment(RootComponent);
	Atmosphere->TransformMode = ESkyAtmosphereTransformMode::PlanetTopAtComponentTransform;
	Atmosphere->SetRelativeLocation(FVector(0, 0, -150000.f));   // valley floor / "sea level" 1.5 km below the start
	Atmosphere->SetMieScatteringScale(0.0062f);
	Atmosphere->SetMieAnisotropy(0.82f);
	Atmosphere->SetAerialPespectiveViewDistanceScale(2.2f);
	Atmosphere->SetHeightFogContribution(1.0f);

	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	SkyLight->SetupAttachment(RootComponent);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->bRealTimeCapture = true;
	SkyLight->SourceType = ESkyLightSourceType::SLS_CapturedScene;
	SkyLight->bLowerHemisphereIsBlack = false;
	SkyLight->LowerHemisphereColor = FLinearColor(0.55f, 0.6f, 0.68f);
	SkyLight->SetIntensity(1.0f);

	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("HeightFog"));
	Fog->SetupAttachment(RootComponent);
	Fog->SetRelativeLocation(FVector(0, 0, -60000.f));
	Fog->SetFogDensity(0.035f);
	Fog->SetFogHeightFalloff(0.35f);
	Fog->SetStartDistance(1500.f);
	Fog->SetFogMaxOpacity(0.92f);

	Clouds = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Clouds"));
	Clouds->SetupAttachment(RootComponent);
	Clouds->SetLayerBottomAltitude(0.25f);    // km above the atmosphere ground (-1.5 km) -> sea of clouds in the valleys
	Clouds->SetLayerHeight(0.85f);

	Post = CreateDefaultSubobject<UPostProcessComponent>(TEXT("PostProcess"));
	Post->SetupAttachment(RootComponent);
	Post->bUnbound = true;
}

void AFrostEnvironment::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	// sun direction: light travels away from the sun
	const FRotator SunRot(-SunElevation, 180.f + SunAzimuth, 0.f);
	Sun->SetWorldRotation(SunRot);
	Sun->SetIntensity(SunLux);
	Clouds->SetVisibility(bClouds);

	FPostProcessSettings& S = Post->Settings;
	S.bOverride_AutoExposureMethod = true;        S.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
	S.bOverride_AutoExposureApplyPhysicalCameraExposure = true; S.AutoExposureApplyPhysicalCameraExposure = false;
	S.bOverride_AutoExposureBias = true;          S.AutoExposureBias = Exposure;
	S.bOverride_BloomIntensity = true;            S.BloomIntensity = 0.32f;
	S.bOverride_MotionBlurAmount = true;          S.MotionBlurAmount = 0.35f;
	S.bOverride_MotionBlurMax = true;             S.MotionBlurMax = 1.5f;
	S.bOverride_VignetteIntensity = true;         S.VignetteIntensity = 0.32f;
	S.bOverride_FilmGrainIntensity = true;        S.FilmGrainIntensity = 0.05f;
	S.bOverride_SceneFringeIntensity = true;      S.SceneFringeIntensity = 0.18f;
	S.bOverride_ColorSaturation = true;           S.ColorSaturation = FVector4(1.0f, 1.0f, 1.04f, 1.05f);
	S.bOverride_ColorContrast = true;             S.ColorContrast = FVector4(1.f, 1.f, 1.f, 1.06f);
	S.bOverride_ColorGammaShadows = true;         S.ColorGammaShadows = FVector4(0.97f, 0.99f, 1.04f, 1.f);
	S.bOverride_ColorGainHighlights = true;       S.ColorGainHighlights = FVector4(1.03f, 1.01f, 0.97f, 1.f);
	S.bOverride_WhiteTemp = true;                 S.WhiteTemp = 5350.f;
	S.bOverride_LensFlareIntensity = true;        S.LensFlareIntensity = 0.12f;
	S.bOverride_LocalExposureHighlightContrastScale = true; S.LocalExposureHighlightContrastScale = 0.75f;
	S.bOverride_LocalExposureShadowContrastScale = true;    S.LocalExposureShadowContrastScale = 0.9f;
	S.bOverride_LumenFinalGatherQuality = true;   S.LumenFinalGatherQuality = 1.25f;
	S.bOverride_LumenSceneLightingQuality = true; S.LumenSceneLightingQuality = 1.f;
	S.bOverride_LumenReflectionQuality = true;    S.LumenReflectionQuality = 1.f;
}
