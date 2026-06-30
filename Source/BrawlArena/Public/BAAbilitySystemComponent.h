// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "BAASC.h"
#include "BAAbilitySystemComponent.generated.h"

/**
 * Compatibility ASC class used by existing Blueprint assets.
 *
 * The project originally named the native ASC UBAASC, while content references
 * BAAbilitySystemComponent. Keep this thin subclass so those assets load.
 */
UCLASS(Blueprintable, ClassGroup=(BrawlArena), meta=(BlueprintSpawnableComponent))
class BRAWLARENA_API UBAAbilitySystemComponent : public UBAASC
{
	GENERATED_BODY()

public:
	UBAAbilitySystemComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
};
