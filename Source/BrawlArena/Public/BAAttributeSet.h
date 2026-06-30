// Copyright © 2024-2026 Sk8r. All rights reserved.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "BAAttributeSet.generated.h"

class FLifetimeProperty;

/**
 * AttributeSet for BrawlArena characters.
 * Defines Health, MaxHealth, SuperCharge, and Damage attributes.
 */
UCLASS()
class BRAWLARENA_API UBAAttributeSet : public UAttributeSet
{
    GENERATED_BODY()

public:
    UBAAttributeSet(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());

    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    // Health attribute (current health, clamped 0 to MaxHealth)
    UPROPERTY(BlueprintReadOnly, ReplicatedUsing = OnRep_Health, Category = "Attributes")
    float Health;

    // MaxHealth attribute (maximum health, default 1000)
    UPROPERTY(BlueprintReadOnly, ReplicatedUsing = OnRep_MaxHealth, Category = "Attributes")
    float MaxHealth;

    // SuperCharge attribute (current super charge, clamped 0 to 100)
    UPROPERTY(BlueprintReadOnly, ReplicatedUsing = OnRep_SuperCharge, Category = "Attributes")
    float SuperCharge;

    // Damage attribute (damage multiplier)
    UPROPERTY(BlueprintReadOnly, ReplicatedUsing = OnRep_Damage, Category = "Attributes")
    float Damage;

    UFUNCTION()
    void OnRep_Health();

    UFUNCTION()
    void OnRep_MaxHealth();

    UFUNCTION()
    void OnRep_SuperCharge();

    UFUNCTION()
    void OnRep_Damage();

public:
    // Getters
    float GetHealth() const { return Health; }
    float GetMaxHealth() const { return MaxHealth; }
    float GetSuperCharge() const { return SuperCharge; }
    float GetDamage() const { return Damage; }

    // Setters
    void SetHealth(float NewHealth);
    void SetMaxHealth(float NewMaxHealth);
    void SetSuperCharge(float NewSuperCharge);
    void SetDamage(float NewDamage);

    // Apply damage
    void ApplyDamage(float DamageAmount);

    // Heal
    void Heal(float HealAmount);

    // Add super charge
    void AddSuperCharge(float ChargeAmount);
};
