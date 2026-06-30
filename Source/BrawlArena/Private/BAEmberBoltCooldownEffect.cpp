// Copyright BrawlArena. All Rights Reserved.

#include "BAEmberBoltCooldownEffect.h"

#include "GameplayEffectComponents/TargetTagsGameplayEffectComponent.h"
#include "GameplayTagContainer.h"

UBAEmberBoltCooldownEffect::UBAEmberBoltCooldownEffect(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	DurationPolicy = EGameplayEffectDurationType::HasDuration;
	DurationMagnitude = FScalableFloat(0.5f);

	FInheritedTagContainer GrantedTags;
	GrantedTags.Added.AddTag(FGameplayTag::RequestGameplayTag(TEXT("Cooldown.EmberBolt")));

	UTargetTagsGameplayEffectComponent* TargetTagsComponent =
		ObjectInitializer.CreateDefaultSubobject<UTargetTagsGameplayEffectComponent>(
			this,
			TEXT("TargetTagsGameplayEffectComponent"));
	TargetTagsComponent->SetAndApplyTargetTagChanges(GrantedTags);
	GEComponents.Add(TargetTagsComponent);
}
