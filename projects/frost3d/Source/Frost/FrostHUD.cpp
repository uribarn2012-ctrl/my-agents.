#include "FrostHUD.h"
#include "FrostSkier.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "CanvasItem.h"
#include "Engine/Texture2D.h"

FString AFrostHUD::FormatTime(float T)
{
	const int32 M = FMath::FloorToInt(T / 60.f);
	const float S = T - M * 60.f;
	return FString::Printf(TEXT("%d:%05.2f"), M, S);
}

void AFrostHUD::Text(const FString& S, float X, float Y, float Size, const FLinearColor& C, bool bBold, bool bCenter)
{
	if (!Font) Font = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
	if (!Font) return;
	FSlateFontInfo Info(Font, FMath::RoundToInt(Size * Scale), bBold ? FName("Bold") : FName("Regular"));
	FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(S), Info, C);
	Item.bCentreX = bCenter;
	Item.EnableShadow(FLinearColor(0.f, 0.02f, 0.06f, 0.45f * C.A), FVector2D(1.5f, 1.5f) * Scale);
	Canvas->DrawItem(Item);
}

void AFrostHUD::Rect(float X, float Y, float W, float H, const FLinearColor& C)
{
	FCanvasTileItem T(FVector2D(X, Y), FVector2D(W, H), C);
	T.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(T);
}

void AFrostHUD::DrawHUD()
{
	Super::DrawHUD();
	const AFrostSkier* Sk = Cast<AFrostSkier>(GetOwningPawn());
	if (!Sk || !Canvas) return;
	const float W = Canvas->ClipX, H = Canvas->ClipY;
	Scale = H / 1080.f;
	const FLinearColor White(1.f, 1.f, 1.f, 0.95f), Soft(1.f, 1.f, 1.f, 0.6f), Warm(1.f, 0.62f, 0.25f, 1.f);

	// logo
	Text(TEXT("F R O S T"), 70.f * Scale, 44.f * Scale, 22.f, FLinearColor(1, 1, 1, 0.8f), true, false);

	// clock + progress
	Text(FormatTime(Sk->GetRunTime()), W * 0.5f, 34.f * Scale, 40.f, White, true);
	const float BarW = 360.f * Scale, BarX = W * 0.5f - BarW * 0.5f, BarY = 96.f * Scale;
	Rect(BarX, BarY, BarW, 4.f * Scale, FLinearColor(1, 1, 1, 0.22f));
	Rect(BarX, BarY, BarW * Sk->GetProgress(), 4.f * Scale, FLinearColor(1, 1, 1, 0.85f));
	Rect(BarX + BarW * Sk->GetProgress() - 5.f * Scale, BarY - 4.f * Scale, 10.f * Scale, 12.f * Scale, Warm);
	if (Sk->GetBestTime() > 0.f)
	{
		Text(FString::Printf(TEXT("BEST  %s"), *FormatTime(Sk->GetBestTime())), W * 0.5f, 110.f * Scale, 16.f, Soft);
	}

	// speed
	const int32 Kmh = FMath::RoundToInt(Sk->GetSpeedKmh());
	Text(FString::Printf(TEXT("%d"), Kmh), W - 170.f * Scale, H - 150.f * Scale, 64.f, White, true);
	Text(TEXT("km/h"), W - 170.f * Scale, H - 58.f * Scale, 18.f, White);

	switch (Sk->GetRunState())
	{
	case EFrostRun::Ready:
		Text(TEXT("PRESS  W  OR  \u2191  TO  DROP IN"), W * 0.5f, H * 0.16f, 34.f, White, true);
		Rect(W * 0.5f - 560.f * Scale, H - 84.f * Scale, 1120.f * Scale, 54.f * Scale, FLinearColor(0.01f, 0.025f, 0.06f, 0.62f));
		Text(TEXT("A / D  steer      W  tuck      S  brake      SPACE  pop      R  restart      ESC  quit"), W * 0.5f, H - 74.f * Scale, 19.f, White);
		break;
	case EFrostRun::Crashed:
		Text(TEXT("WIPEOUT"), W * 0.5f, H * 0.17f, 72.f, Warm, true);
		Text(Sk->GetMessage(), W * 0.5f, H * 0.17f + 112.f * Scale, 22.f, White);
		Text(TEXT("R  to restart"), W * 0.5f, H * 0.17f + 150.f * Scale, 18.f, Soft);
		break;
	case EFrostRun::Finished:
		Text(TEXT("FINISH"), W * 0.5f, H * 0.13f, 72.f, White, true);
		Text(FormatTime(Sk->GetRunTime()), W * 0.5f, H * 0.13f + 108.f * Scale, 44.f, Warm, true);
		if (Sk->IsNewBest()) Text(TEXT("NEW BEST"), W * 0.5f, H * 0.13f + 172.f * Scale, 22.f, White, true);
		if (Sk->GetStateTime() > 1.5f) Text(TEXT("R  or  ENTER  to ski again"), W * 0.5f, H * 0.13f + 210.f * Scale, 18.f, Soft);
		break;
	default:
		if (Sk->IsAirborne()) { }
		break;
	}
}
