// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BAProjectile.generated.h"

class USphereComponent;
class UStaticMeshComponent;
class UProjectileMovementComponent;
class UPointLightComponent;
class UNiagaraComponent;
class UBAAttributeSet;

/**
 * ABAProjectile — generic magic projectile (e.g. Pyra's Ember Bolt).
 * Glowing emissive sphere + point light + straight-line projectile movement.
 * VFX (Niagara) and damage (GAS GameplayEffect) layer on via Blueprint child.
 */
UCLASS()
class BRAWLARENA_API ABAProjectile : public AActor
{
	GENERATED_BODY()

public:
	ABAProjectile();

	virtual void BeginPlay() override;

	UFUNCTION(BlueprintCallable, Category = "BA|Projectile")
	void SetDamage(float NewDamageAmount) { DamageAmount = NewDamageAmount; }

	UFUNCTION(BlueprintCallable, Category = "BA|Projectile")
	void SetSourceActor(AActor* NewSourceActor) { SourceActor = NewSourceActor; }

protected:
	UFUNCTION()
	void HandleHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	void ApplyDamageToActor(AActor* TargetActor) const;
	UBAAttributeSet* FindAttributeSet(AActor* TargetActor) const;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "BA|Projectile")
	TObjectPtr<USphereComponent> Collision;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "BA|Projectile")
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "BA|Projectile")
	TObjectPtr<UPointLightComponent> Glow;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "BA|Projectile")
	TObjectPtr<UNiagaraComponent> Trail;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "BA|Projectile")
	TObjectPtr<UProjectileMovementComponent> Movement;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "BA|Projectile")
	float DamageAmount = 25.0f;

	UPROPERTY(Transient)
	TObjectPtr<AActor> SourceActor;
};
