#include "FrostGameMode.h"
#include "FrostSkier.h"
#include "FrostHUD.h"

AFrostGameMode::AFrostGameMode()
{
	DefaultPawnClass = AFrostSkier::StaticClass();
	HUDClass = AFrostHUD::StaticClass();
}
