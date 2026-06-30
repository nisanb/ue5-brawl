// Copyright BrawlArena. All Rights Reserved.

#include "BAGameMode.h"
#include "BAPlayerState.h"
#include "BAGameState.h"

ABAGameMode::ABAGameMode()
{
	// DefaultPawnClass is intentionally left as nullptr here;
	// BP_BAGameMode sets it to BP_PyraCharacter via the Blueprint subclass CDO.
	PlayerStateClass = ABAPlayerState::StaticClass();
	GameStateClass   = ABAGameState::StaticClass();
}
