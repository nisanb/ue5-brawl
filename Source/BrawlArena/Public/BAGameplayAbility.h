// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "BAGameplayAbility.generated.h"

/**
 * Shared base class for BrawlArena gameplay abilities.
 *
 * Blueprint ability assets derive from this class for a stable native parent.
 */
UCLASS(Abstract, Blueprintable)
class BRAWLARENA_API UBAGameplayAbility : public UGameplayAbility
{
	GENERATED_BODY()

public:
	UBAGameplayAbility();
};
