# Herramienta de desarrollo Windows; no es dependencia del sitio publicado.
param([string]$Original = 'C:\Users\kathe\Downloads\logo.png')
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$backup = Join-Path $project 'backup\identidad'
$assets = Join-Path $project 'assets\images\identidad'
New-Item -ItemType Directory -Force -Path $backup, $assets | Out-Null
$saved = Join-Path $backup 'logo-original.png'
if (!(Test-Path -LiteralPath $saved)) { Copy-Item -LiteralPath $Original -Destination $saved }
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Collections.Generic;
public static class LogoMask {
  public static void Extract(string source, string target) {
    using (var src = new Bitmap(source)) {
      int w = src.Width, h = src.Height;
      var pixels = new Color[w*h]; var mask = new bool[w*h];
      var queue = new Queue<int>();
      for(int y=0;y<h;y++) for(int x=0;x<w;x++) pixels[y*w+x]=src.GetPixel(x,y);
      // El marco rectangular gris/negro pertenece al archivo, no al emblema.
      for(int y=0;y<h;y++) for(int x=0;x<w;x++) {
        int i=y*w+x; var c=pixels[i];
        bool frame=(x<=2||y<=2||x>=w-3||y>=h-3) && Math.Max(c.R,Math.Max(c.G,c.B))-Math.Min(c.R,Math.Min(c.G,c.B))<=2;
        bool white=Math.Min(c.R,Math.Min(c.G,c.B))>=235 && Math.Max(c.R,Math.Max(c.G,c.B))-Math.Min(c.R,Math.Min(c.G,c.B))<12;
        if(frame || (white&&(x<=4||y<=4||x>=w-5||y>=h-5))) { mask[i]=true;queue.Enqueue(i); }
      }
      while(queue.Count>0) {
        int i=queue.Dequeue(), x=i%w,y=i/w;
        foreach(int j in new int[]{x>0?i-1:-1,x<w-1?i+1:-1,y>0?i-w:-1,y<h-1?i+w:-1}) {
          if(j<0||mask[j]) continue;
          var c=pixels[j]; int lo=Math.Min(c.R,Math.Min(c.G,c.B)),hi=Math.Max(c.R,Math.Max(c.G,c.B));
          if(lo>=235 && hi-lo<12) {mask[j]=true;queue.Enqueue(j);}
        }
      }
      using(var dst=new Bitmap(w,h,PixelFormat.Format32bppArgb)) {
        int transparent=0,edges=0;
        for(int y=0;y<h;y++) for(int x=0;x<w;x++) {
          int i=y*w+x; var c=pixels[i];
          if(mask[i]) {transparent++;continue;}
          bool edge=false;
          foreach(int j in new int[]{x>0?i-1:-1,x<w-1?i+1:-1,y>0?i-w:-1,y<h-1?i+w:-1}) if(j>=0&&mask[j]) edge=true;
          // Descontaminar solo el borde externo, sin tocar blancos interiores.
          if(edge) {
            Color inner=c; double best=0;
            for(int dy=-2;dy<=2;dy++) for(int dx=-2;dx<=2;dx++) {
              int xx=x+dx,yy=y+dy;
              if(xx<0||yy<0||xx>=w||yy>=h||mask[yy*w+xx])continue;
              var n=pixels[yy*w+xx];
              double d=(255-n.R)*(255-n.R)+(255-n.G)*(255-n.G)+(255-n.B)*(255-n.B);
              if(d>best) {best=d;inner=n;}
            }
            if(best>0) {
              double a=((255-c.R)*(255-inner.R)+(255-c.G)*(255-inner.G)+(255-c.B)*(255-inner.B))/best;
              if(a>0.03&&a<0.98) {
                int r=(int)Math.Round(Math.Max(0,Math.Min(255,(c.R-255*(1-a))/a)));
                int g=(int)Math.Round(Math.Max(0,Math.Min(255,(c.G-255*(1-a))/a)));
                int b=(int)Math.Round(Math.Max(0,Math.Min(255,(c.B-255*(1-a))/a)));
                c=Color.FromArgb((int)Math.Round(a*255),r,g,b);edges++;
              }
            }
          }
          dst.SetPixel(x,y,c);
        }
        dst.Save(target,ImageFormat.Png);
        Console.WriteLine("RGBA {0}x{1}; fondo transparente: {2}; borde suavizado: {3}",w,h,transparent,edges);
      }
    }
  }
}
'@
[LogoMask]::Extract($saved, (Join-Path $assets 'logo-transparente.png'))
Get-FileHash -LiteralPath $saved -Algorithm SHA256
