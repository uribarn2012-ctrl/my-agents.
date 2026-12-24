#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "FrostHUD.generated.h"

class UFont;

/** Minimal race UI: speed, clock, course progress and short messages. */
UCLASS()
class FROST_API AFrostHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
private:
	UPROPERTY() TObjectPtr<UFont> Font;
	void Text(const FString& S, float X, float Y, float Size, const FLinearColor& C, bool bBold = false, bool bCenter = true);
	void Rect(float X, float Y, float W, float H, const FLinearColor& C);
	static FString FormatTime(float T);
	float Scale = 1.f;
};
