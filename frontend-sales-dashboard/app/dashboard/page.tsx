"use client"
import { div } from 'motion/react-client'
import React, { useEffect, useState } from 'react'
import UploadPanel from '../components/UploadPanel'
import NavBar from '../components/NavBar'

export default function DashboardPanel() {
  return (
    <div>
      <NavBar />
      <UploadPanel />
    </div>
  )
}
