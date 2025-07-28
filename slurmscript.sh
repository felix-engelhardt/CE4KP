#!/bin/bash
 
# This is all paramter combinations being tested
declare -a instance_types=("uncorrelated" "strongly_correlated")
declare -a instance_sizes=(10 25 50 100)
declare -a indices=(0)
declare -a favoured_spaces=("p" "n" "c")

cf_type="$1"
 
# For all instances
for instance_type in ${instance_types[@]}
do
    for instance_size in ${instance_sizes[@]}
    do
        for favoured_space in ${favoured_spaces[@]}
        do
            for instance_index in ${indices[@]}
            do
                # Submit the job to SLURM
                sbatch jobscript.sh $instance_type $instance_size $cf_type $favoured_space 0.05 $instance_index
                sbatch jobscript.sh $instance_type $instance_size $cf_type $favoured_space 0.2 $instance_index
        done
    done
done