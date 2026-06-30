// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "BAGameState.generated.h"

/**
 * ABAGameState — replicates match state to all clients.
 *
 * M0/M1: stub only.
 * M4: adds gem count, match timer, phase (pre-match / in-progress / end).
 */
UCLASS()
class BRAWLARENA_API ABAGameState : public AGameStateBase
{
	GENERATED_BODY()
};
