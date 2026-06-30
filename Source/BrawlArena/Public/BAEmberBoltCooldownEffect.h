// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "GameplayEffect.h"
#include "BAEmberBoltCooldownEffect.generated.h"

/**
 * Native cooldown effect for Ember Bolt.
 *
 * Grants Cooldown.EmberBolt so GameplayAbility cooldown validation passes in
 * UE 5.8's GameplayEffectComponent-based GAS model.
 */
UCLASS()
class BRAWLARENA_API UBAEmberBoltCooldownEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UBAEmberBoltCooldownEffect(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
};
