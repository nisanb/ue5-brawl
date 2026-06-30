// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "BAGameMode.generated.h"

/**
 * ABAGameMode — base game mode for all BrawlArena match types.
 *
 * M0/M1: minimal stub; DefaultPawnClass overridden in BP_BAGameMode to BP_PyraCharacter.
 * M4: subclassed for Gem Grab logic (spawner, win condition, bot fill).
 */
UCLASS()
class BRAWLARENA_API ABAGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ABAGameMode();
};
