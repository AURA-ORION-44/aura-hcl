 <!--  vue d'affichage du détail ds clients. Doit etre affichée en cliquant sur un bouton -->
<script setup>
import { ref } from 'vue'

// component logic
// declare some reactive state here.

import ECGChart from '@/components/ECGChart.vue';
import BarChart from '@/components/BarChart.vue';

</script>

<template>
  <header class="page-header">
    <div class="heading">
      <h2 class="service-name">Service de réanimation</h2>
    </div>
    <div class="title-row">
      <div>
        <h1 class="page-title"> Détail Patient</h1>
      </div>
    </div>
  </header>

  <div class="monitoring-patient-box">
    
  </div>

</template>

<style scoped>

.monitoring-patient-box {
  border: 5px solid #e9eaee; /* thin border around the box */
   border-radius: 8px; /* rounded corners */
   box-sizing: border-box;
   background: #fff; /* white background */
   padding: 20px 24px; /* space inside the box */
   width: 100%;
  
}

</style>
